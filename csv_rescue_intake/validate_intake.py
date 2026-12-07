#!/usr/bin/env python3
"""Offline, metadata-only intake for the advertised USD 29 CSV import rescue.

Deliberately NOT a booking, data uploader, payment checker, or customer data
processor. The validator never echoes submitted values; no networking or
third-party dependencies. Human approval and secure funding remain mandatory.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from collections.abc import Mapping

MAX_METADATA_BYTES = 4096
MAX_ROWS = 500
MAX_COLUMNS = 20
FIXED_PRICE_USD = 29
REQUIRED = frozenset({
    "file_count", "approximate_rows", "column_count", "request_type",
    "cleanup_rule_count", "has_reproduction_steps", "target_schema_known",
    "sample_kind", "preferred_output", "acceptance_criteria_defined",
    "deadline_days", "contains_personal_data", "contains_credentials",
    "contains_sensitive_production_data", "requires_live_login",
    "requires_third_party_api", "written_scope_approved",
    "secure_payment_arrangement_confirmed",
})
REQUEST_TYPES = frozenset({"one_reproducible_import_error", "cleanup_rules"})
SAMPLE_KINDS = frozenset({"synthetic_or_redacted", "no_sample_yet"})
OUTPUTS = frozenset({"corrected_csv", "validation_findings"})
BOOLEAN_FIELDS = frozenset({
    "has_reproduction_steps", "target_schema_known",
    "acceptance_criteria_defined", "contains_personal_data",
    "contains_credentials", "contains_sensitive_production_data",
    "requires_live_login", "requires_third_party_api",
    "written_scope_approved", "secure_payment_arrangement_confirmed",
})
SENSITIVE = frozenset({
    "contains_personal_data", "contains_credentials",
    "contains_sensitive_production_data", "requires_live_login",
    "requires_third_party_api",
})


def result(status: str, reasons: tuple[str, ...] = ()) -> dict[str, object]:
    """Code-only reasons; no customer-provided text, file names or values."""
    return {
        "schema": "mira.csv-rescue-intake.v1",
        "status": status,
        "reason_codes": sorted(set(reasons)),
        "advertised_fixed_scope_usd": FIXED_PRICE_USD,
        "fixed_scope_rows_max": MAX_ROWS,
        "fixed_scope_columns_max": MAX_COLUMNS,
        "human_scope_review_required": True,
        "payment_before_work_required": True,
        "funding_or_secure_payment_verified_by_this_tool": False,
        "work_may_start": False,
        "client_data_processed": False,
        "provider_ack": False,
    }


def validate(metadata: object) -> dict[str, object]:
    if not isinstance(metadata, Mapping):
        return result("INVALID_METADATA", ("NOT_OBJECT",))
    keys = set(metadata)
    if keys != REQUIRED:
        return result("INVALID_METADATA", ("UNEXPECTED_OR_MISSING_FIELDS",))
    if any(type(metadata[k]) is not bool for k in BOOLEAN_FIELDS):
        return result("INVALID_METADATA", ("INVALID_BOOLEAN_TYPE",))
    if any(type(metadata[k]) is not int for k in
           ("file_count", "approximate_rows", "column_count",
            "cleanup_rule_count", "deadline_days")):
        return result("INVALID_METADATA", ("INVALID_INTEGER_TYPE",))
    if (type(metadata["request_type"]) is not str
            or metadata["request_type"] not in REQUEST_TYPES
            or type(metadata["sample_kind"]) is not str
            or metadata["sample_kind"] not in SAMPLE_KINDS
            or type(metadata["preferred_output"]) is not str
            or metadata["preferred_output"] not in OUTPUTS):
        return result("INVALID_METADATA", ("INVALID_ENUM",))

    if any(metadata[key] for key in SENSITIVE):
        return result("BLOCKED_SENSITIVE_OR_PRIVILEGED_SCOPE",
                      ("NO_CUSTOMER_DATA_OR_LIVE_ACCESS_IN_PUBLIC_INTAKE",))
    reasons = []
    if metadata["file_count"] != 1:
        reasons.append("EXACTLY_ONE_CSV_FILE")
    if not 1 <= metadata["approximate_rows"] <= MAX_ROWS:
        reasons.append("ROWS_OUTSIDE_FIXED_SCOPE")
    if not 1 <= metadata["column_count"] <= MAX_COLUMNS:
        reasons.append("COLUMNS_OUTSIDE_FIXED_SCOPE")
    if not 1 <= metadata["deadline_days"] <= 30:
        reasons.append("DEADLINE_OUTSIDE_INITIAL_QUOTE_WINDOW")

    if metadata["request_type"] == "one_reproducible_import_error":
        if metadata["cleanup_rule_count"] != 0:
            reasons.append("ONE_ERROR_CANNOT_INCLUDE_EXTRA_CLEANUP_RULES")
    elif not 1 <= metadata["cleanup_rule_count"] <= 2:
        reasons.append("CLEANUP_RULE_COUNT_MUST_BE_ONE_OR_TWO")
    if reasons:
        return result("OUTSIDE_USD29_FIXED_SCOPE", tuple(reasons))

    details = []
    if (metadata["request_type"] == "one_reproducible_import_error"
            and not metadata["has_reproduction_steps"]):
        details.append("NEED_REPRODUCIBLE_ERROR_STEPS")
    if not metadata["target_schema_known"]:
        details.append("NEED_TARGET_IMPORTER_OR_SCHEMA")
    if not metadata["acceptance_criteria_defined"]:
        details.append("NEED_WRITTEN_ACCEPTANCE_CRITERIA")
    if metadata["sample_kind"] == "no_sample_yet":
        details.append("NEED_SYNTHETIC_OR_REDACTED_EXAMPLE")
    if details:
        return result("NEEDS_QUOTE_DETAILS", tuple(details))

    # User-supplied booleans are NOT reliable evidence of funding or consent.
    # Human verification is required even if both flags are true.
    return result("READY_FOR_HUMAN_QUOTE_NOT_AN_ORDER")


def _reject_duplicate_pairs(pairs: list[tuple[str, object]]) -> dict[str, object]:
    output: dict[str, object] = {}
    for key, value in pairs:
        if key in output:
            raise ValueError("DUPLICATE_JSON_FIELD")
        output[key] = value
    return output


def load_metadata(path: Path) -> object:
    path = Path(path)
    if not path.is_file() or path.is_symlink():
        raise ValueError("NOT_REGULAR_METADATA_FILE")
    size = path.stat().st_size
    if not 0 < size <= MAX_METADATA_BYTES:
        raise ValueError("METADATA_SIZE_INVALID")
    data = path.read_bytes()
    if len(data) != size:
        raise ValueError("METADATA_FILE_CHANGED")
    def reject_constant(_: str) -> object:
        raise ValueError("NONSTANDARD_JSON_NUMBER")
    try:
        return json.loads(
            data.decode("utf-8-sig"),
            object_pairs_hook=_reject_duplicate_pairs,
            parse_constant=reject_constant,
        )
    except (UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError("INVALID_UTF8_JSON") from exc


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Safe metadata-only qualification for a USD 29 CSV rescue quote"
    )
    parser.add_argument("metadata_json", type=Path)
    args = parser.parse_args()
    try:
        report = validate(load_metadata(args.metadata_json))
    except (ValueError, OSError):
        report = result("INVALID_METADATA", ("INVALID_OR_UNSAFE_METADATA_FILE",))
    print(json.dumps(report, sort_keys=True, ensure_ascii=True))
    return 0 if report["status"] == "READY_FOR_HUMAN_QUOTE_NOT_AN_ORDER" else 2


if __name__ == "__main__":
    raise SystemExit(main())
