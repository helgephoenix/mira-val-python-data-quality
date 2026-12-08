"""Mira Val S20 — supplier invoice vs remittance CSV matching, fictional first25.
Python 3.12 stdlib; no remote APIs, model, email, customer data or payments.

Conservative exact one-to-one pairing ONLY: (supplier_id, invoice_id).
No cross-currency conversion, partial-payment aggregation, fuzzy guesses or edits.
Output: deterministic JSON row numbers, HOLD codes and SHA-256, never raw IDs.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import io
import json
import os
import re
import sys
from pathlib import Path

JOB_SHA256 = "42eab272a16111e16f501572de4dfe90456aefb8b643b5eaadb1d93b5ec3eb46"
SCHEMA = "mira.s20.supplier_invoice_remittance.first25.reconciliation.v1"
MANIFEST_SCHEMA = "mira.s20.supplier_remittance.sha256_manifest.v1"
INVOICE_HEADERS = ("supplier_id", "invoice_id", "currency", "invoice_amount")
REMITTANCE_HEADERS = ("remittance_id", "supplier_id", "invoice_id", "currency", "paid_amount")
MAX_ROWS = 25
MAX_BYTES = 65536
ID_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,31}\Z")
MONEY_RE = re.compile(r"(?:0|[1-9][0-9]{0,6})\.[0-9]{2}\Z")
CUR_RE = re.compile(r"[A-Z]{3}\Z")
REPORT_NAME = "S20_RECONCILIATION.json"
MANIFEST_NAME = "S20_SHA256_MANIFEST.json"


class ScopeHold(ValueError):
    """Fail closed: input contract or immutable output is unsafe."""


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def json_bytes(obj: object) -> bytes:
    return (json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=True) + "\n").encode("utf-8")


def parse(raw: bytes, headers: tuple[str, ...], side: str) -> list[dict]:
    """Strict fixed headers; preserve raw IDs only in local memory, never reports."""
    if type(raw) is not bytes:
        raise ScopeHold("HOLD_EXPECTED_BYTES_" + side)
    if len(raw) > MAX_BYTES or not raw or b"\0" in raw:
        raise ScopeHold("HOLD_SIZE_EMPTY_OR_BINARY_" + side)
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ScopeHold("HOLD_EXPECTED_UTF8_" + side) from None
    try:
        reader = csv.reader(io.StringIO(text, newline=""), strict=True)
        first = next(reader, None)
        if first is None or tuple(first) != headers:
            raise ScopeHold("HOLD_EXACT_HEADERS_REQUIRED_" + side)
        result = []
        for fields in reader:
            if len(result) >= MAX_ROWS:
                raise ScopeHold("HOLD_EXCEEDS_FIRST25_" + side)
            if len(fields) != len(headers):
                raise ScopeHold("HOLD_MISSING_OR_EXTRA_COLUMN_" + side)
            if any("\n" in cell or "\r" in cell or len(cell) > 160 for cell in fields):
                raise ScopeHold("HOLD_UNSUPPORTED_MULTILINE_OR_CELL_LENGTH_" + side)
            values = dict(zip(headers, fields))
            result.append({"number": len(result) + 2, "values": values, "codes": set(), "partner": None})
        if not result:
            raise ScopeHold("HOLD_EMPTY_DATA_" + side)
        return result
    except csv.Error:
        raise ScopeHold("HOLD_MALFORMED_CSV_" + side) from None


def valid_id(cell: str, column: str, codes: set[str]) -> bool:
    if cell == "":
        codes.add("HOLD_MISSING_" + column.upper())
        return False
    if not ID_RE.fullmatch(cell):
        codes.add("HOLD_INVALID_" + column.upper())
        return False
    return True


def cents(cell: str, codes: set[str]) -> int | None:
    if not MONEY_RE.fullmatch(cell):
        codes.add("HOLD_INVALID_AMOUNT")
        return None
    major, minor = cell.split(".")
    amount = int(major) * 100 + int(minor)
    if amount == 0:
        codes.add("HOLD_ZERO_AMOUNT")
        return None
    return amount


def prepare(rows: list[dict], side: str) -> None:
    amount_field = "invoice_amount" if side == "invoice" else "paid_amount"
    for row in rows:
        values = row["values"]
        issues = row["codes"]
        valid_id(values["supplier_id"], "supplier_id", issues)
        valid_id(values["invoice_id"], "invoice_id", issues)
        if side == "remittance":
            valid_id(values["remittance_id"], "remittance_id", issues)
        if not CUR_RE.fullmatch(values["currency"]):
            issues.add("HOLD_INVALID_CURRENCY")
        row["cents"] = cents(values[amount_field], issues)
        row["key"] = (
            (values["supplier_id"], values["invoice_id"])
            if ID_RE.fullmatch(values["supplier_id"]) and ID_RE.fullmatch(values["invoice_id"])
            else None
        )


def analyze(invoice_raw: bytes, remittance_raw: bytes) -> dict:
    """One deterministic report; no guessing or modifying either CSV source."""
    invoices = parse(invoice_raw, INVOICE_HEADERS, "invoices")
    remittances = parse(remittance_raw, REMITTANCE_HEADERS, "remittances")
    prepare(invoices, "invoice")
    prepare(remittances, "remittance")

    # A payment reference is not a unique identifier if it is repeated.
    remit_ids: dict[str, list[dict]] = collections.defaultdict(list)
    for row in remittances:
        ref = row["values"]["remittance_id"]
        if ID_RE.fullmatch(ref):
            remit_ids[ref].append(row)
    for same in remit_ids.values():
        if len(same) > 1:
            for row in same:
                row["codes"].add("HOLD_DUPLICATE_REMITTANCE_ID")

    # Same casefold key with differing exact spelling is ambiguous, not a match.
    spellings: dict[tuple[str, str], set[tuple[str, str]]] = collections.defaultdict(set)
    all_rows = invoices + remittances
    for row in all_rows:
        if row["key"] is not None:
            folded = (row["key"][0].casefold(), row["key"][1].casefold())
            spellings[folded].add(row["key"])
    ambiguous = {key for key, originals in spellings.items() if len(originals) > 1}
    for row in all_rows:
        if row["key"] is not None and (
            row["key"][0].casefold(), row["key"][1].casefold()
        ) in ambiguous:
            row["codes"].add("HOLD_AMBIGUOUS_ID")

    iv: dict[tuple[str, str], list[dict]] = collections.defaultdict(list)
    rm: dict[tuple[str, str], list[dict]] = collections.defaultdict(list)
    for row in invoices:
        if row["key"] is not None:
            iv[row["key"]].append(row)
    for row in remittances:
        if row["key"] is not None:
            rm[row["key"]].append(row)

    paired = []
    for key in sorted(set(iv) | set(rm)):
        irows, rrows = iv.get(key, []), rm.get(key, [])
        if (key[0].casefold(), key[1].casefold()) in ambiguous:
            continue
        if len(irows) > 1:
            for row in irows + rrows:
                row["codes"].add("HOLD_MULTIPLE_INVOICES")
        if len(rrows) > 1:
            for row in irows + rrows:
                row["codes"].add("HOLD_MULTIPLE_REMITTANCES")
        if not irows:
            for row in rrows:
                row["codes"].add("HOLD_NO_INVOICE")
        if not rrows:
            for row in irows:
                row["codes"].add("HOLD_NO_REMITTANCE")
        if len(irows) != 1 or len(rrows) != 1:
            continue
        irow, rrow = irows[0], rrows[0]
        if irow["codes"] or rrow["codes"]:
            if not irow["codes"]:
                irow["codes"].add("HOLD_COUNTERPART_INVALID")
            if not rrow["codes"]:
                rrow["codes"].add("HOLD_COUNTERPART_INVALID")
            continue
        if irow["values"]["currency"] != rrow["values"]["currency"]:
            irow["codes"].add("HOLD_CURRENCY_MISMATCH")
            rrow["codes"].add("HOLD_CURRENCY_MISMATCH")
        if irow["cents"] != rrow["cents"]:
            irow["codes"].add("HOLD_AMOUNT_MISMATCH")
            rrow["codes"].add("HOLD_AMOUNT_MISMATCH")
        if not irow["codes"] and not rrow["codes"]:
            irow["partner"] = rrow["number"]
            rrow["partner"] = irow["number"]
            paired.append({"invoice_row_number": irow["number"], "remittance_row_number": rrow["number"]})

    def lines(rows: list[dict]) -> list[dict]:
        out = []
        for row in rows:
            issues = sorted(row["codes"])
            if row["partner"] is None and not issues:
                raise ScopeHold("HOLD_INTERNAL_UNCLASSIFIED_ROW")
            out.append({
                "row_number": row["number"],
                "status": "MATCH_EXACT" if row["partner"] is not None else "HOLD",
                "partner_row_number": row["partner"],
                "issue_codes": issues,
            })
        return out

    inv_lines, rem_lines = lines(invoices), lines(remittances)
    held_invoices = sum(x["status"] == "HOLD" for x in inv_lines)
    held_remittances = sum(x["status"] == "HOLD" for x in rem_lines)
    codes = collections.Counter(
        issue for row in inv_lines + rem_lines for issue in row["issue_codes"]
    )
    return {
        "schema": SCHEMA,
        "source_job_sha256": JOB_SHA256,
        "input_sha256": {
            "supplier_invoices": sha256(invoice_raw),
            "remittances": sha256(remittance_raw),
        },
        "fixed_scope": {
            "max_rows_each": MAX_ROWS,
            "supplier_invoices_headers": list(INVOICE_HEADERS),
            "remittances_headers": list(REMITTANCE_HEADERS),
            "one_to_one_exact_case_sensitive_ids": True,
            "partial_or_split_payments_not_combined": True,
            "fx_and_tax_assurance": False,
        },
        "summary": {
            "invoice_rows": len(invoices),
            "remittance_rows": len(remittances),
            "matched_pairs": len(paired),
            "held_invoice_rows": held_invoices,
            "held_remittance_rows": held_remittances,
            "issue_code_counts": dict(sorted(codes.items())),
            "status": "HOLD_REVIEW_REQUIRED" if held_invoices or held_remittances else "ALL_EXACT_MATCHES",
        },
        "invoice_rows": inv_lines,
        "remittance_rows": rem_lines,
        "matched_row_pairs": sorted(paired, key=lambda x: x["invoice_row_number"]),
        "originals_modified": False,
        "report_contains_raw_supplier_or_invoice_ids": False,
        "real_client_records_used": False,
        "paid_order_or_payment_verified": False,
        "note": "Fictional validation-only first25. HOLD does not imply a financial error; manual review required.",
    }


def manifest(invoice_raw: bytes, remittance_raw: bytes, report_bytes: bytes) -> dict:
    return {
        "schema": MANIFEST_SCHEMA,
        "source_job_sha256": JOB_SHA256,
        "self_hash_excluded": True,
        "source_originals_preserved": True,
        "files": {
            "FICTIONAL_SUPPLIER_INVOICES.csv": {"bytes": len(invoice_raw), "sha256": sha256(invoice_raw)},
            "FICTIONAL_REMITTANCES.csv": {"bytes": len(remittance_raw), "sha256": sha256(remittance_raw)},
            REPORT_NAME: {"bytes": len(report_bytes), "sha256": sha256(report_bytes)},
        },
    }


def checked_sources(a: Path, b: Path, out: Path) -> tuple[bytes, bytes]:
    if not a.is_file() or not b.is_file() or a.resolve() == b.resolve():
        raise ScopeHold("HOLD_TWO_DISTINCT_INPUT_FILES_REQUIRED")
    if a.resolve() in (out / REPORT_NAME, out / MANIFEST_NAME) or b.resolve() in (
        out / REPORT_NAME, out / MANIFEST_NAME
    ):
        raise ScopeHold("HOLD_INPUT_OUTPUT_COLLISION")
    if a.stat().st_size > MAX_BYTES or b.stat().st_size > MAX_BYTES:
        raise ScopeHold("HOLD_INPUT_SIZE_CAP")
    return a.read_bytes(), b.read_bytes()


def write_once(path: Path, data: bytes) -> None:
    if path.exists():
        if path.is_file() and path.read_bytes() == data:
            return  # repeatable; never overwrite existing bytes
        raise ScopeHold("HOLD_EXISTING_REPORT_CONFLICT_" + path.name)
    with path.open("xb") as file:
        file.write(data)
        file.flush()
        os.fsync(file.fileno())


def execute(invoices: Path, remittances: Path, out: Path, verify: bool = False) -> dict:
    original_a, original_b = checked_sources(invoices, remittances, out)
    report = analyze(original_a, original_b)
    report_raw = json_bytes(report)
    manifest_raw = json_bytes(manifest(original_a, original_b, report_raw))
    if verify:
        for name, expected in ((REPORT_NAME, report_raw), (MANIFEST_NAME, manifest_raw)):
            if not (out / name).is_file() or (out / name).read_bytes() != expected:
                raise ScopeHold("HOLD_OUTPUT_MISSING_OR_SHA_MISMATCH_" + name)
    else:
        if out.exists() and not out.is_dir():
            raise ScopeHold("HOLD_OUTPUT_NOT_A_DIRECTORY")
        out.mkdir(parents=True, exist_ok=True)
        write_once(out / REPORT_NAME, report_raw)
        write_once(out / MANIFEST_NAME, manifest_raw)
    if invoices.read_bytes() != original_a or remittances.read_bytes() != original_b:
        raise ScopeHold("HOLD_SOURCE_CHANGED_DURING_RUN")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Synthetic-only first25 supplier invoice vs remittance CSV cross-file review")
    parser.add_argument("supplier_invoices", type=Path)
    parser.add_argument("remittances", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--verify", action="store_true", help="Check exact deterministic output bytes and input SHA.")
    args = parser.parse_args(argv)
    try:
        report = execute(args.supplier_invoices, args.remittances, args.out, args.verify)
        print(json.dumps({
            "status": "VERIFY_PASS" if args.verify else report["summary"]["status"],
            "invoice_rows": report["summary"]["invoice_rows"],
            "remittance_rows": report["summary"]["remittance_rows"],
            "matched_pairs": report["summary"]["matched_pairs"],
            "held_invoice_rows": report["summary"]["held_invoice_rows"],
            "held_remittance_rows": report["summary"]["held_remittance_rows"],
            "source_job_sha256": JOB_SHA256,
        }, sort_keys=True))
        return 0 if args.verify or report["summary"]["status"] == "ALL_EXACT_MATCHES" else 1
    except (ScopeHold, OSError) as exc:
        print(json.dumps({"status": "HOLD_INPUT_OR_OUTPUT", "reason": str(exc)[:150]}, sort_keys=True))
        return 2


if __name__ == "__main__":
    sys.exit(main())
