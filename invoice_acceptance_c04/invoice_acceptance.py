"""C04 synthetic invoice CSV validation only. Never process customer invoices."""
import argparse
import csv
import datetime
import hashlib
import io
import json
import os
import re
import sys
import tempfile
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

FIELDS = ("invoice_id", "invoice_date", "currency", "subtotal", "tax", "total")
GATES = ("G1_STRUCTURE", "G2_REDACTION", "G3_UNIQUE_ID",
         "G4_DATE_CURRENCY", "G5_AMOUNT_RECONCILIATION")
ALLOWED = frozenset(("USD", "EUR", "GBP", "CHF"))
ID_PATTERN = re.compile(r"FICT-[0-9]{3}\Z")
DATE_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
MONEY_PATTERN = re.compile(r"(?:0|[1-9][0-9]*)(?:\.[0-9]{1,2})?\Z")
SENSITIVE = re.compile(r"(?i)(?:https?://|www\.|[\w.+-]+@[\w.-]+\.[a-z]{2,}|"
                       r"\b(?:password|secret|token|apikey|api_key|iban|bank_account|ssn)\b)")
VERSION = "mira.invoice.acceptance.c04.v1"

class SampleHold(ValueError):
    def __init__(self, code):
        super().__init__(code)
        self.code = code

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def read_rows(raw):
    if len(raw) > 65536:
        raise SampleHold("OVER_SYNTHETIC_64KB")
    if b"\x00" in raw:
        raise SampleHold("BINARY_INPUT")
    try:
        body = raw.decode("utf-8-sig")
    except UnicodeError:
        raise SampleHold("EXPECTED_UTF8") from None
    try:
        reader = csv.reader(io.StringIO(body, newline=""), strict=True)
        if next(reader, None) != list(FIELDS):
            raise SampleHold("EXACT_HEADER_REQUIRED")
        rows = []
        for record in reader:
            if len(record) != len(FIELDS):
                raise SampleHold("COLUMN_COUNT_MISMATCH")
            if any("\n" in x or "\r" in x or len(x) > 64 for x in record):
                raise SampleHold("MULTILINE_OR_LONG_CELL")
            rows.append((reader.line_num, record))
            if len(rows) > 10:
                raise SampleHold("NOT_EXACTLY_TEN_ROWS")
    except csv.Error:
        raise SampleHold("MALFORMED_CSV") from None
    if len(rows) != 10:
        raise SampleHold("NOT_EXACTLY_TEN_ROWS")
    return rows

def redact_gate(rows):
    for _, cells in rows:
        if not ID_PATTERN.fullmatch(cells[0]):
            raise SampleHold("FICTIONAL_ID_REQUIRED")
        for value in cells:
            if SENSITIVE.search(value) or value.lstrip().startswith(("=", "+", "@")):
                raise SampleHold("SENSITIVE_OR_FORMULA_CONTENT")
    # Guard for this fixed fictional fixture, NOT general-purpose DLP.

def money(text):
    if not MONEY_PATTERN.fullmatch(text):
        return None
    try:
        return Decimal(text).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None

def valid_date(text):
    if not DATE_PATTERN.fullmatch(text):
        return False
    try:
        datetime.date.fromisoformat(text)
        return True
    except ValueError:
        return False

def inspect(raw):
    rows = read_rows(raw)
    redact_gate(rows)
    seen = set()
    issues = []
    def add(line, gate, code):
        issues.append((line, gate, code))
    for line, cells in rows:
        ident, date, currency, subtotal, tax, total = cells
        if ident in seen:
            add(line, GATES[2], "DUPLICATE_INVOICE_ID")
        seen.add(ident)
        if not valid_date(date):
            add(line, GATES[3], "INVALID_DATE")
        if currency not in ALLOWED:
            add(line, GATES[3], "UNSUPPORTED_CURRENCY")
        amounts = []
        for label, value in zip(("SUBTOTAL", "TAX", "TOTAL"), (subtotal, tax, total)):
            amt = money(value)
            amounts.append(amt)
            if amt is None:
                add(line, GATES[4], "INVALID_" + label)
        if all(x is not None for x in amounts) and amounts[0] + amounts[1] != amounts[2]:
            add(line, GATES[4], "AMOUNT_MISMATCH")
    counts = Counter(gate for _, gate, _ in issues)
    codes = Counter(code for _, _, code in issues)
    gate_status = {
        GATES[0]: "PASS", GATES[1]: "PASS",
        GATES[2]: "FAIL" if counts[GATES[2]] else "PASS",
        GATES[3]: "FAIL" if counts[GATES[3]] else "PASS",
        GATES[4]: "FAIL" if counts[GATES[4]] else "PASS"
    }
    output = io.StringIO(newline="")
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(("csv_line", "gate", "issue_code"))
    writer.writerows(issues)
    issues_csv = output.getvalue().encode("utf-8")
    summary = {
        "schema": VERSION,
        "status": "REVIEW_REQUIRED" if issues else "PASS",
        "record_count": len(rows),
        "gate_status": gate_status,
        "issue_count": len(issues),
        "issue_code_counts": dict(sorted(codes.items())),
        "source_sha256": sha(raw),
        "issues_csv_sha256": sha(issues_csv),
        "source_modified": False,
        "raw_values_in_output": False,
        "real_invoice_used": False,
        "client_contract_verified": False,
        "payment_verified": False,
        "work_may_start": False,
        "note": "Fictional 10-row CSV only. No PDF, OCR, xlsx, client work or financial assurance."
    }
    return issues_csv, summary

def atomic(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".c04-", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(content)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def run(source, output):
    if source.is_symlink() or not source.is_file() or source.suffix.lower() != ".csv":
        raise SampleHold("REGULAR_CSV_FILE_REQUIRED")
    if output.is_symlink() or (output.exists() and not output.is_dir()):
        raise SampleHold("UNSAFE_OUTPUT_DIRECTORY")
    for filename in ("issues.csv", "summary.json"):
        candidate = output / filename
        if source.resolve() == candidate.resolve() or candidate.is_symlink():
            raise SampleHold("OUTPUT_PATH_COLLISION")
    raw = source.read_bytes()
    issues_csv, summary = inspect(raw)
    atomic(output / "issues.csv", issues_csv)
    atomic(output / "summary.json",
           (json.dumps(summary, sort_keys=True, indent=2) + "\n").encode())
    return summary

def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline fictional C04 10-invoice CSV acceptance QA")
    parser.add_argument("source", type=Path, help="Fictional CSV only")
    parser.add_argument("--out", type=Path, required=True, help="Isolated report directory")
    args = parser.parse_args(argv)
    try:
        result = run(args.source, args.out)
    except SampleHold as exc:
        print(json.dumps({"status": "HOLD", "reason_code": exc.code,
                          "work_may_start": False}, sort_keys=True))
        return 2
    except OSError:
        print(json.dumps({"status": "HOLD", "reason_code": "IO_ERROR",
                          "work_may_start": False}, sort_keys=True))
        return 2
    print(json.dumps({
        "status": result["status"], "record_count": result["record_count"],
        "gate_status": result["gate_status"], "issue_count": result["issue_count"],
        "source_sha256": result["source_sha256"], "work_may_start": False
    }, sort_keys=True))
    return 1 if result["issue_count"] else 0

if __name__ == "__main__":
    sys.exit(main())
