#!/usr/bin/env python3
"""CSV deduplication demo: offline, standard-library-only, auditable, default exact."""
from __future__ import annotations
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile

def read_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        cols = reader.fieldnames
        if not cols or any(not c for c in cols) or len(set(cols)) != len(cols):
            raise ValueError("CSV must have unique, non-empty column headers")
        rows = []
        for index, row in enumerate(reader, 2):
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f"Malformed CSV row {index}: wrong column count")
            rows.append(row)
    return list(cols), rows

def dedupe(rows: list[dict[str,str]], cols: list[str], *,
           key_fields: list[str] | None = None,
           case_insensitive: bool = False) -> tuple[list[dict[str,str]], dict]:
    if key_fields:
        if len(set(key_fields)) != len(key_fields):
            raise ValueError("Duplicate key field requested")
        missing = set(key_fields) - set(cols)
        if missing:
            raise ValueError(f"Missing key fields: {', '.join(sorted(missing))}")
    def normalize(value: str) -> str:
        return value.casefold() if case_insensitive else value
    def key(row: dict[str, str]):
        fields = key_fields or cols
        return tuple(normalize(row[col]) for col in fields)
    def completeness(row: dict[str, str]) -> int:
        return sum(bool(row[col].strip()) for col in cols)

    # In keyed mode only, choose the most complete row for each business key;
    # preserve the earliest original position when completeness ties.
    # Missing/blank key values are NEVER grouped: safer than deleting real records.
    seen: dict[tuple[str, ...], int] = {}
    kept: list[dict[str, str]] = []
    kept_positions: list[int] = []
    dropped = 0
    replacements = 0
    for source_index, row in enumerate(rows):
        identifier = key(row)
        if key_fields and any(not value.strip() for value in identifier):
            kept.append(row.copy())
            kept_positions.append(source_index)
            continue
        if identifier not in seen:
            seen[identifier] = len(kept)
            kept.append(row.copy())
            kept_positions.append(source_index)
            continue
        pos = seen[identifier]
        if key_fields:
            # One keyed record may replace another only if it preserves EVERY
            # nonblank, non-key value from both. Conflicting values and two
            # complementary incomplete records require explicit human review.
            # Report record positions only: never print or leak cell values.
            nonkeys = [col for col in cols if col not in key_fields]
            prior = kept[pos]
            def contains_all_nonblank(candidate: dict[str, str],
                                      other: dict[str, str]) -> bool:
                return all(not other[col].strip() or
                           candidate[col] == other[col] for col in nonkeys)
            if not (contains_all_nonblank(prior, row) or
                    contains_all_nonblank(row, prior)):
                raise ValueError(
                    "HOLD_AMBIGUOUS_KEY_COLLISION: "
                    f"records {kept_positions[pos] + 1},{source_index + 1}; "
                    "no rows deleted")
        dropped += 1
        if key_fields and completeness(row) > completeness(kept[pos]):
            kept[pos] = row.copy()
            kept_positions[pos] = source_index
            replacements += 1
    report = {
        "mode": "business_key_best_row" if key_fields else "exact_full_row",
        "key_fields": key_fields or [],
        "case_insensitive": case_insensitive,
        "input_rows": len(rows),
        "output_rows": len(kept),
        "removed_rows": dropped,
        "more_complete_replacements": replacements,
        "preserved_order": True,
    }
    assert len(rows) == len(kept) + dropped
    return kept, report

def save_csv_safely(path: Path, cols: list[str], rows: list[dict[str,str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="._csv_dedupe_", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=cols, extrasaction="raise")
            writer.writeheader()
            writer.writerows(rows)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()

def run(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_csv", type=Path)
    parser.add_argument("output_csv", type=Path)
    parser.add_argument("--key-fields", default=None,
                        help="Optional comma-separated business keys; changes from exact to best-row mode")
    parser.add_argument("--case-insensitive", action="store_true",
                        help="Compare case-insensitively, preserving original output text")
    parser.add_argument("--overwrite", action="store_true", help="Allow replacing an existing output file")
    args = parser.parse_args(argv)
    inp = args.input_csv.expanduser().resolve()
    out = args.output_csv.expanduser().resolve()
    if not inp.is_file():
        raise ValueError("Input file does not exist")
    if inp == out:
        raise ValueError("Refusing to overwrite the source input CSV")
    report_path = out.with_suffix(out.suffix + ".report.json")
    if out.exists() and not args.overwrite:
        raise ValueError("Output exists: specify --overwrite explicitly")
    if report_path.exists() and not args.overwrite:
        raise ValueError("Report exists: specify --overwrite explicitly")
    key_fields = [k.strip() for k in args.key_fields.split(",")] if args.key_fields else None
    if key_fields and any(not k for k in key_fields):
        raise ValueError("Empty key name")
    cols, rows = read_csv(inp)
    cleaned, report = dedupe(rows, cols, key_fields=key_fields,
                             case_insensitive=args.case_insensitive)
    if out.exists() and out.is_symlink():
        raise ValueError("Refusing to replace a symlink output")
    save_csv_safely(out, cols, cleaned)
    result = {
        "status": "PASS_LOCAL_SYNTHETIC_DEMO" if "synthetic" in inp.name else "COMPLETED_LOCAL_CSV",
        **report, "input_csv":str(inp), "output_csv":str(out),
        "input_sha256":sha256_file(inp), "output_sha256":sha256_file(out),
        "offline":True, "sent_externally":False,
    }
    report_path.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return result

if __name__ == "__main__":
    try:
        print(json.dumps(run(), indent=2))
    except (ValueError, UnicodeError, OSError, csv.Error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(2)
