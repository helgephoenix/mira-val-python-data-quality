"""Windows-runnable unit tests for metadata-only CSV rescue intake."""
from __future__ import annotations

import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from validate_intake import (MAX_METADATA_BYTES, load_metadata, result, validate)


def example():
    return {
        "file_count": 1,
        "approximate_rows": 120,
        "column_count": 8,
        "request_type": "one_reproducible_import_error",
        "cleanup_rule_count": 0,
        "has_reproduction_steps": True,
        "target_schema_known": True,
        "sample_kind": "synthetic_or_redacted",
        "preferred_output": "corrected_csv",
        "acceptance_criteria_defined": True,
        "deadline_days": 3,
        "contains_personal_data": False,
        "contains_credentials": False,
        "contains_sensitive_production_data": False,
        "requires_live_login": False,
        "requires_third_party_api": False,
        "written_scope_approved": False,
        "secure_payment_arrangement_confirmed": False,
    }


class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / "example.json"

    def write(self, payload):
        self.path.write_text(json.dumps(payload), encoding="utf-8")
        return self.path

    def test_one_error_with_fictional_sample_ready_for_human_quote(self):
        r = validate(example())
        self.assertEqual(r["status"], "READY_FOR_HUMAN_QUOTE_NOT_AN_ORDER")
        self.assertFalse(r["work_may_start"])

    def test_two_cleanup_rules_fixed_scope(self):
        data = example()
        data["request_type"] = "cleanup_rules"
        data["cleanup_rule_count"] = 2
        data["has_reproduction_steps"] = False
        data["preferred_output"] = "validation_findings"
        self.assertEqual(validate(data)["status"], "READY_FOR_HUMAN_QUOTE_NOT_AN_ORDER")

    def test_three_cleanup_rules_out_of_scope(self):
        data = example()
        data["request_type"] = "cleanup_rules"
        data["cleanup_rule_count"] = 3
        self.assertEqual(validate(data)["status"], "OUTSIDE_USD29_FIXED_SCOPE")

    def test_cleanup_rules_zero_out_of_scope(self):
        data = example()
        data["request_type"] = "cleanup_rules"
        self.assertEqual(validate(data)["status"], "OUTSIDE_USD29_FIXED_SCOPE")

    def test_one_error_cannot_include_cleanup(self):
        data = example()
        data["cleanup_rule_count"] = 1
        self.assertEqual(validate(data)["status"], "OUTSIDE_USD29_FIXED_SCOPE")

    def test_more_than_one_file_out_of_scope(self):
        data = example()
        data["file_count"] = 2
        self.assertIn("EXACTLY_ONE_CSV_FILE", validate(data)["reason_codes"])

    def test_at_exact_upper_bound(self):
        data = example()
        data["approximate_rows"] = 500
        data["column_count"] = 20
        self.assertEqual(validate(data)["status"], "READY_FOR_HUMAN_QUOTE_NOT_AN_ORDER")

    def test_rows_501_hold(self):
        data = example()
        data["approximate_rows"] = 501
        self.assertIn("ROWS_OUTSIDE_FIXED_SCOPE", validate(data)["reason_codes"])

    def test_columns_21_hold(self):
        data = example()
        data["column_count"] = 21
        self.assertIn("COLUMNS_OUTSIDE_FIXED_SCOPE", validate(data)["reason_codes"])

    def test_zero_rows_hold(self):
        data = example()
        data["approximate_rows"] = 0
        self.assertEqual(validate(data)["status"], "OUTSIDE_USD29_FIXED_SCOPE")

    def test_negative_deadline_hold(self):
        data = example()
        data["deadline_days"] = -1
        self.assertIn("DEADLINE_OUTSIDE_INITIAL_QUOTE_WINDOW",
                      validate(data)["reason_codes"])

    def test_missing_reproduction_details(self):
        data = example()
        data["has_reproduction_steps"] = False
        self.assertIn("NEED_REPRODUCIBLE_ERROR_STEPS",
                      validate(data)["reason_codes"])

    def test_missing_target_schema(self):
        data = example()
        data["target_schema_known"] = False
        self.assertIn("NEED_TARGET_IMPORTER_OR_SCHEMA", validate(data)["reason_codes"])

    def test_missing_acceptance_criteria(self):
        data = example()
        data["acceptance_criteria_defined"] = False
        self.assertIn("NEED_WRITTEN_ACCEPTANCE_CRITERIA", validate(data)["reason_codes"])

    def test_missing_synthetic_sample(self):
        data = example()
        data["sample_kind"] = "no_sample_yet"
        self.assertEqual(validate(data)["status"], "NEEDS_QUOTE_DETAILS")

    def test_credentials_block(self):
        data = example()
        data["contains_credentials"] = True
        self.assertEqual(validate(data)["status"], "BLOCKED_SENSITIVE_OR_PRIVILEGED_SCOPE")

    def test_personal_data_block(self):
        data = example()
        data["contains_personal_data"] = True
        self.assertEqual(validate(data)["status"], "BLOCKED_SENSITIVE_OR_PRIVILEGED_SCOPE")

    def test_production_sensitive_block(self):
        data = example()
        data["contains_sensitive_production_data"] = True
        self.assertEqual(validate(data)["status"], "BLOCKED_SENSITIVE_OR_PRIVILEGED_SCOPE")

    def test_live_login_block(self):
        data = example()
        data["requires_live_login"] = True
        self.assertEqual(validate(data)["status"], "BLOCKED_SENSITIVE_OR_PRIVILEGED_SCOPE")

    def test_paid_api_block(self):
        data = example()
        data["requires_third_party_api"] = True
        self.assertEqual(validate(data)["status"], "BLOCKED_SENSITIVE_OR_PRIVILEGED_SCOPE")

    def test_unexpected_text_field_rejected_without_echo(self):
        data = example()
        secret = "PRIVATE-CUSTOMER-TOKEN-DO-NOT-PUBLISH"
        data["private_notes"] = secret
        response = json.dumps(validate(data))
        self.assertEqual(validate(data)["status"], "INVALID_METADATA")
        self.assertNotIn(secret, response)

    def test_boolean_as_integer_rejected(self):
        data = example()
        data["approximate_rows"] = True
        self.assertEqual(validate(data)["status"], "INVALID_METADATA")

    def test_integer_as_boolean_rejected(self):
        data = example()
        data["contains_credentials"] = 0
        self.assertEqual(validate(data)["status"], "INVALID_METADATA")

    def test_missing_required_property_rejected(self):
        data = example()
        del data["file_count"]
        self.assertEqual(validate(data)["status"], "INVALID_METADATA")

    def test_unknown_request_type_rejected(self):
        data = example()
        data["request_type"] = "scrape_private_customers"
        self.assertEqual(validate(data)["status"], "INVALID_METADATA")

    def test_funding_flags_never_infer_payment_received(self):
        data = example()
        data["written_scope_approved"] = True
        data["secure_payment_arrangement_confirmed"] = True
        response = validate(data)
        self.assertFalse(response["funding_or_secure_payment_verified_by_this_tool"])
        self.assertFalse(response["work_may_start"])
        self.assertFalse(response["provider_ack"])

    def test_non_mapping_rejected(self):
        self.assertEqual(validate("sensitive raw data")["status"], "INVALID_METADATA")

    def test_read_valid_utf8_json(self):
        data = example()
        self.write(data)
        self.assertEqual(load_metadata(self.path), data)

    def test_duplicate_json_key_rejected(self):
        self.path.write_text('{"file_count":1,"file_count":2}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "DUPLICATE_JSON_FIELD"):
            load_metadata(self.path)

    def test_nonstandard_json_number_rejected(self):
        self.path.write_text('{"value":NaN}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "NONSTANDARD_JSON_NUMBER"):
            load_metadata(self.path)

    def test_json_size_cap(self):
        self.path.write_bytes(b"{" + b"x" * MAX_METADATA_BYTES + b"}")
        with self.assertRaisesRegex(ValueError, "METADATA_SIZE_INVALID"):
            load_metadata(self.path)

    def test_missing_file_rejected(self):
        with self.assertRaises(ValueError):
            load_metadata(self.root / "missing.json")

    def test_cli_no_real_data_and_success(self):
        self.write(example())
        p = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).with_name("validate_intake.py")), str(self.path)],
            capture_output=True, text=True, timeout=4, check=False,
        )
        self.assertEqual(p.returncode, 0)
        obj = json.loads(p.stdout)
        self.assertEqual(obj["status"], "READY_FOR_HUMAN_QUOTE_NOT_AN_ORDER")
        self.assertEqual(obj["advertised_fixed_scope_usd"], 29)
        self.assertFalse(obj["client_data_processed"])

    def test_cli_holds_sensitive_scope_without_echo(self):
        data = example()
        data["contains_credentials"] = True
        self.write(data)
        p = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).with_name("validate_intake.py")), str(self.path)],
            capture_output=True, text=True, timeout=4, check=False,
        )
        self.assertEqual(p.returncode, 2)
        self.assertEqual(json.loads(p.stdout)["status"],
                         "BLOCKED_SENSITIVE_OR_PRIVILEGED_SCOPE")

    def test_not_customer_data_processor(self):
        r = result("READY_FOR_HUMAN_QUOTE_NOT_AN_ORDER")
        self.assertTrue(r["human_scope_review_required"])
        self.assertTrue(r["payment_before_work_required"])
        self.assertFalse(r["work_may_start"])
        self.assertFalse(r["client_data_processed"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
