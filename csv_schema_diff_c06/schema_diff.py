"""C06: deterministic, offline, SYNTHETIC-only two-CSV schema diff.

No network, imports, file repair, spreadsheet generation or buyer data.
Reports field names/counts/types and source hashes; never raw cell values.
This simple synthetic-only guard is not comprehensive DLP.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import sys
import tempfile
from collections import Counter
from decimal import Decimal
from pathlib import Path

VERSION = "mira.synthetic.schema_diff.c06.v1"
HEADER = re.compile(r"[a-z][a-z0-9_]{0,31}\Z")
IDENT = re.compile(r"FICT-[0-9]{3}\Z")
ISO = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
AMOUNT = re.compile(r"(?:0|[1-9][0-9]*)(?:\.[0-9]{1,2})?\Z")
TEXT = re.compile(r"[A-Za-z][A-Za-z0-9 _-]{0,31}\Z")
SECRET = re.compile(
    r"(?i)(?:https?://|www\.|[\w.+-]+@[\w.-]+\.[a-z]{2,}|"
    r"\b(?:password|secret|token|apikey|api_key|iban|bank|ssn|passport)\b)"
)
SENSITIVE_HEADERS = ("email", "address", "phone", "mobile", "password",
                     "token", "secret", "iban", "bank", "customer_name",
                     "first_name", "last_name", "date_of_birth", "ssn")
MAX_BYTES = 32768
MAX_ROWS = 20
MAX_COLS = 12

class ScopeHold(ValueError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code

def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()

def kind(value: str) -> str:
    if IDENT.fullmatch(value):
        return "FICTIONAL_ID"
    if ISO.fullmatch(value):
        try:
            dt.date.fromisoformat(value)
        except ValueError:
            raise ScopeHold("INVALID_ISO_DATE") from None
        return "DATE"
    if AMOUNT.fullmatch(value):
        # Recognition only, never output a numeric cell or transform its value.
        return "DECIMAL"
    if TEXT.fullmatch(value):
        return "TEXT"
    raise ScopeHold("UNSAFE_OR_UNSUPPORTED_CELL")

def load(raw: bytes) -> dict:
    if len(raw) > MAX_BYTES:
        raise ScopeHold("FILE_EXCEEDS_32KB")
    if b"\x00" in raw:
        raise ScopeHold("BINARY_INPUT")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeError:
        raise ScopeHold("EXPECTED_UTF8") from None
    try:
        reader = csv.reader(io.StringIO(text, newline=""), strict=True)
        headers = next(reader, None)
        if not headers:
            raise ScopeHold("MISSING_HEADER")
        if len(headers) > MAX_COLS:
            raise ScopeHold("TOO_MANY_COLUMNS")
        if len(set(headers)) != len(headers):
            raise ScopeHold("DUPLICATE_HEADER")
        if any(not HEADER.fullmatch(h) or
               any(fragment in h for fragment in SENSITIVE_HEADERS)
               for h in headers):
            raise ScopeHold("UNSAFE_HEADER")
        if "order_id" not in headers:
            raise ScopeHold("FICTIONAL_ORDER_ID_COLUMN_REQUIRED")
        rows = []
        order_ids = set()
        for row in reader:
            if len(row) != len(headers):
                raise ScopeHold("RAGGED_ROW")
            if len(rows) == MAX_ROWS:
                raise ScopeHold("TOO_MANY_ROWS")
            if any(not isinstance(value, str) or
                   len(value) > 40 or
                   "\n" in value or "\r" in value or
                   SECRET.search(value) or
                   value.lstrip().startswith(("=", "+", "-", "@"))
                   for value in row):
                raise ScopeHold("UNSAFE_CELL")
            order_id = row[headers.index("order_id")]
            if not IDENT.fullmatch(order_id):
                raise ScopeHold("FICTIONAL_ID_REQUIRED")
            if order_id in order_ids:
                raise ScopeHold("DUPLICATE_FICTIONAL_ID")
            order_ids.add(order_id)
            rows.append(row)
    except csv.Error:
        raise ScopeHold("MALFORMED_CSV") from None
    if not rows:
        raise ScopeHold("EMPTY_DATA_ROWS")
    summary = {}
    for i, header in enumerate(headers):
        observed = [row[i] for row in rows if row[i] != ""]
        types = sorted({kind(value) for value in observed})
        summary[header] = {
            "inferred_type": ("EMPTY" if not types else
                              types[0] if len(types) == 1 else "MIXED"),
            "blank_count": len(rows) - len(observed)
        }
    return {"columns": headers, "rows": len(rows), "column_profiles": summary,
            "source_sha256": sha(raw)}

def inspect(before: bytes, after: bytes) -> tuple[bytes, dict]:
    a = load(before)
    b = load(after)
    before_columns = a["columns"]
    after_columns = b["columns"]
    old_set, new_set = set(before_columns), set(after_columns)
    added = sorted(new_set - old_set)
    removed = sorted(old_set - new_set)
    shared = sorted(old_set & new_set)
    changes = []
    def change(issue, column, old, new):
        changes.append({"change_type": issue, "column": column,
                        "before": str(old), "after": str(new)})
    for column in added:
        change("ADDED", column, "", b["column_profiles"][column]["inferred_type"])
    for column in removed:
        change("REMOVED", column, a["column_profiles"][column]["inferred_type"], "")
    for column in shared:
        old = a["column_profiles"][column]
        new = b["column_profiles"][column]
        if old["inferred_type"] != new["inferred_type"]:
            change("TYPE_CHANGED", column, old["inferred_type"], new["inferred_type"])
        if old["blank_count"] != new["blank_count"]:
            change("BLANK_COUNT_CHANGED", column, old["blank_count"], new["blank_count"])
    common_old = [name for name in before_columns if name in new_set]
    common_new = [name for name in after_columns if name in old_set]
    if common_old != common_new:
        change("COMMON_COLUMN_ORDER_CHANGED", "*", "|".join(common_old),
               "|".join(common_new))
    if a["rows"] != b["rows"]:
        change("ROW_COUNT_CHANGED", "*", a["rows"], b["rows"])
    changes.sort(key=lambda c: (c["change_type"], c["column"]))
    data = io.StringIO(newline="")
    writer = csv.writer(data, lineterminator="\n")
    writer.writerow(("change_type", "column", "before", "after"))
    for entry in changes:
        writer.writerow((entry["change_type"], entry["column"],
                         entry["before"], entry["after"]))
    report_csv = data.getvalue().encode("utf-8")
    summary = {
        "schema": VERSION,
        "status": "DIFF_FOUND" if changes else "MATCH",
        "source_before_sha256": a["source_sha256"],
        "source_after_sha256": b["source_sha256"],
        "rows_before": a["rows"], "rows_after": b["rows"],
        "columns_before": len(before_columns), "columns_after": len(after_columns),
        "added_columns": added, "removed_columns": removed,
        "shared_columns": shared,
        "changes": changes,
        "change_count": len(changes),
        "diff_csv_sha256": sha(report_csv),
        "originals_modified": False,
        "cell_values_in_report": False,
        "source_files_fictional_only": True,
        "buyer_verified": False, "funding_verified": False,
        "work_may_start": False,
        "guarantee_of_import_success": False,
        "note": "Synthetic schema drift demonstration only. No imports, repairs or customer data."
    }
    return report_csv, summary

def atomic(path: Path, raw: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".c06-", dir=str(path.parent))
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def run(before: Path, after: Path, output: Path) -> dict:
    if any(p.is_symlink() or not p.is_file() or p.suffix.lower() != ".csv"
           for p in (before, after)):
        raise ScopeHold("TWO_LOCAL_REGULAR_CSV_FILES_REQUIRED")
    if before.resolve() == after.resolve():
        raise ScopeHold("FILES_MUST_BE_DISTINCT")
    if output.is_symlink() or (output.exists() and not output.is_dir()):
        raise ScopeHold("UNSAFE_OUTPUT_DIRECTORY")
    if any((output / name).resolve() in (before.resolve(), after.resolve())
           for name in ("schema_diff.csv", "schema_diff.json")):
        raise ScopeHold("INPUT_OUTPUT_COLLISION")
    raw_a, raw_b = before.read_bytes(), after.read_bytes()
    diff_csv, summary = inspect(raw_a, raw_b)
    atomic(output / "schema_diff.csv", diff_csv)
    atomic(output / "schema_diff.json",
           (json.dumps(summary, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return summary

def main(argv=None):
    parser = argparse.ArgumentParser(description="Offline deterministic synthetic two-file CSV schema diff")
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = run(args.before, args.after, args.out)
    except ScopeHold as exc:
        print(json.dumps({"status": "HOLD", "reason_code": exc.code,
                          "work_may_start": False}, sort_keys=True))
        return 2
    except OSError:
        print(json.dumps({"status": "HOLD", "reason_code": "IO_ERROR",
                          "work_may_start": False}, sort_keys=True))
        return 2
    print(json.dumps({
        "status": report["status"], "change_count": report["change_count"],
        "rows_before": report["rows_before"],
        "rows_after": report["rows_after"],
        "diff_csv_sha256": report["diff_csv_sha256"],
        "work_may_start": False
    }, sort_keys=True))
    return 1 if report["change_count"] else 0

if __name__ == "__main__":
    sys.exit(main())
