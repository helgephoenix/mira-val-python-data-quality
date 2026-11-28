#!/usr/bin/env python3
"""Offline, privacy-first .eml to Excel-compatible CSV demo (stdlib only)."""
from __future__ import annotations
import argparse
import csv
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import tempfile
from collections import Counter
from datetime import timezone
from email import policy
from email.parser import BytesParser
from email.utils import parsedate_to_datetime, parseaddr
from html.parser import HTMLParser
from pathlib import Path

EMAIL_RE = re.compile(r"(?<!\w)[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}(?!\w)", re.I)
PHONE_RE = re.compile(r"(?<!\w)\+?\d[\d ()-]{7,}\d(?!\w)")
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]+")
KEYWORDS = (
    ("billing", ("invoice", "receipt", "payment", "refund", "rechnung", "оплата", "рахунок")),
    ("support", ("error", "bug", "failed", "broken", "login", "problem", "помилка", "ошибка")),
    ("sales", ("quote", "pricing", "proposal", "estimate", "order", "angebot", "замовлення")),
)
HEADERS = ("case_id","received_utc","sender_ref","category","priority",
           "has_attachment","body_chars","subject","excerpt","review_flags")


class VisibleHTML(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag in ("script", "style"):
            self.hidden += 1
        elif tag in ("p", "br", "div", "li"):
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style") and self.hidden:
            self.hidden -= 1
        elif tag in ("p", "div", "li"):
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        if not self.hidden:
            self.parts.append(data)

    def text(self) -> str:
        return " ".join("".join(self.parts).split())


def redact(text: str) -> str:
    return PHONE_RE.sub("[PHONE]", EMAIL_RE.sub("[EMAIL]", text))


def safe_cell(value: object, limit: int = 220) -> str:
    text = CONTROL_RE.sub(" ", str(value or "")).strip()[:limit]
    if text.lstrip().startswith(("=", "+", "-", "@", "\t", "\r")):
        text = "'" + text
    return text


def extract_text(msg) -> str:
    plain: list[str] = []
    html: list[str] = []
    for part in msg.walk():
        if part.is_multipart() or part.get_content_disposition() == "attachment":
            continue
        kind = part.get_content_type()
        if kind not in ("text/plain", "text/html"):
            continue
        try:
            content = part.get_content()
        except (UnicodeError, LookupError, ValueError, KeyError):
            continue
        if not isinstance(content, str):
            continue
        if kind == "text/plain":
            plain.append(content)
        else:
            parser = VisibleHTML()
            parser.feed(content)
            html.append(parser.text())
    return "\n".join(plain if plain else html).strip()


def classify(subject: str, body: str) -> tuple[str, str]:
    text = (subject + "\n" + body[:3000]).casefold()
    category = "general"
    for label, terms in KEYWORDS:
        if any(term in text for term in terms):
            category = label
            break
    urgent = ("urgent", "asap", "critical", "sofort", "терміново", "срочно")
    priority = "high" if any(term in text for term in urgent) else "normal"
    return category, priority


def parse_record(raw: bytes, secret: bytes, include_text: bool = False) -> tuple[dict, str, list[str]]:
    msg = BytesParser(policy=policy.default).parsebytes(raw)
    sender = parseaddr(str(msg.get("From", "")))[1].strip().casefold()
    subject = str(msg.get("Subject", ""))
    body = extract_text(msg)
    flags: list[str] = []
    try:
        dt = parsedate_to_datetime(str(msg.get("Date", "")))
        if dt is None:
            raise ValueError("date missing")
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        date_utc = dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError, OverflowError, IndexError):
        date_utc = ""
        flags.append("REVIEW_DATE")
    if not sender:
        flags.append("REVIEW_SENDER")
    if not body:
        flags.append("REVIEW_BODY")
    has_attachment = any(part.get_content_disposition() == "attachment" for part in msg.walk())
    if has_attachment:
        flags.append("ATTACHMENT_NOT_PROCESSED")
    mid = str(msg.get("Message-ID", "")).strip().lower()
    fingerprint = hashlib.sha256(raw).hexdigest()
    identity = "id:" + mid if mid else "raw:" + fingerprint
    case_id = hashlib.sha256(identity.encode("utf-8", errors="replace")).hexdigest()[:20]
    sender_ref = (
        hmac.new(secret, sender.encode("utf-8"), hashlib.sha256).hexdigest()[:16]
        if sender else ""
    )
    category, priority = classify(subject, body)
    if include_text:
        safe_subject = safe_cell(redact(subject), 160)
        excerpt = safe_cell(redact(body[:600]), 220)
    else:
        safe_subject = "[OMITTED]"
        excerpt = "[OMITTED]"
    row = {
        "case_id": case_id, "received_utc": date_utc, "sender_ref": sender_ref,
        "category": category, "priority": priority,
        "has_attachment": "yes" if has_attachment else "no",
        "body_chars": len(body), "subject": safe_subject, "excerpt": excerpt,
        "review_flags": "|".join(flags),
    }
    return row, identity, flags


def atomic_text(path: Path, write_fn) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".mira-", dir=str(path.parent), text=False)
    try:
        with os.fdopen(fd, "w", encoding="utf-8-sig", newline="") as f:
            write_fn(f)
            f.flush()
            os.fsync(f.fileno())
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def convert(input_dir: Path, output_csv: Path, audit_json: Path,
            *, secret: bytes | None = None, include_text: bool = False,
            max_bytes: int = 2_000_000, limit: int = 5000) -> dict:
    if not input_dir.is_dir() or input_dir.is_symlink():
        raise ValueError("input must be a real directory")
    if max_bytes <= 0 or limit <= 0:
        raise ValueError("limits must be positive")
    if output_csv.resolve() == audit_json.resolve():
        raise ValueError("CSV and audit outputs cannot be the same path")
    all_paths = sorted(input_dir.glob("*.eml"), key=lambda p: p.name.casefold())
    if len(all_paths) > limit:
        raise ValueError("message count exceeds limit")
    secret_was_provided = secret is not None
    secret = secret if secret is not None else secrets.token_bytes(32)
    if len(secret) < 16:
        raise ValueError("HMAC secret must be at least 16 bytes")
    records: list[dict] = []
    seen: dict[str, str] = {}
    flag_counts: Counter[str] = Counter()
    count_duplicates = 0
    conflict_duplicates = 0
    for path in all_paths:
        if path.is_symlink() or not path.is_file():
            raise ValueError("symlink or non-file .eml refused")
        if path.stat().st_size > max_bytes:
            raise ValueError("mail file exceeds max-bytes limit")
        raw = path.read_bytes()
        row, identity, flags = parse_record(raw, secret, include_text=include_text)
        rawhash = hashlib.sha256(raw).hexdigest()
        if identity in seen:
            count_duplicates += 1
            if seen[identity] != rawhash:
                conflict_duplicates += 1
            continue
        seen[identity] = rawhash
        records.append(row)
        flag_counts.update(flags)
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fieldnames=HEADERS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
    audit = {
        "schema": "mira.email_sheet.audit.v1",
        "input_files": len(all_paths),
        "rows_exported": len(records),
        "duplicates_skipped": count_duplicates,
        "conflicting_message_ids": conflict_duplicates,
        "review_counts": dict(sorted(flag_counts.items())),
        "include_text": include_text,
        "sender_refs_stable_between_runs": secret_was_provided,
        "attachments_extracted": False,
        "network_calls": 0,
        "note": "Synthetic-demo tool. Inspect any optional free text before sharing; pattern redaction is not a PII guarantee.",
    }
    csv_text = buf.getvalue()
    audit_text = json.dumps(audit, indent=2, sort_keys=True) + "\n"
    atomic_text(output_csv, lambda f: f.write(csv_text))
    atomic_text(audit_json, lambda f: f.write(audit_text))
    return audit


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_dir", type=Path, help="folder of .eml files; no network")
    parser.add_argument("--csv", required=True, type=Path, help="Excel-compatible UTF-8 CSV output")
    parser.add_argument("--audit", required=True, type=Path, help="aggregate audit JSON")
    parser.add_argument("--include-text", action="store_true", help="include redacted subject/excerpt (requires acknowledgment)")
    parser.add_argument("--ack-sensitive-data", action="store_true", help="you have permission to process text")
    parser.add_argument("--secret-file", type=Path, help="private >=16-byte key for stable pseudonyms")
    parser.add_argument("--max-bytes", type=int, default=2_000_000)
    parser.add_argument("--limit", type=int, default=5000)
    args = parser.parse_args(argv)
    if args.include_text and not args.ack_sensitive_data:
        parser.error("--include-text requires --ack-sensitive-data")
    if args.secret_file and (not args.secret_file.is_file() or args.secret_file.is_symlink()):
        parser.error("secret-file must be an existing regular private file")
    key = args.secret_file.read_bytes() if args.secret_file else None
    audit = convert(args.input_dir, args.csv, args.audit, secret=key,
                    include_text=args.include_text, max_bytes=args.max_bytes,
                    limit=args.limit)
    print(json.dumps(audit, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
