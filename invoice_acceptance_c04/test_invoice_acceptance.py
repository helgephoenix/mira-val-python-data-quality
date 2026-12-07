"""C04 independently runnable Windows/Python 3.12 stdlib unit tests."""
import csv
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import invoice_acceptance as v

HERE = Path(__file__).resolve().parent
SAMPLE = HERE / "fictional_ten_invoices.csv"

def rows_of(raw=None):
    if raw is None:
        raw = SAMPLE.read_bytes()
    return list(csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline="")))

def raw_of(rows):
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerows(rows)
    return out.getvalue().encode("utf-8")

def modified(row, field, value, raw=None):
    table = rows_of(raw)
    table[row][v.FIELDS.index(field)] = value
    return raw_of(table)

def clean():
    table = rows_of()
    table[3][0] = "FICT-003"
    table[4][1] = "2024-02-29"
    table[5][2] = "USD"
    table[6][5] = "2.40"
    table[7][3] = "3.00"
    table[8][3] = "0.00"
    return raw_of(table)

class InvoiceAcceptanceTests(unittest.TestCase):
    def assert_hold(self, raw, code):
        with self.assertRaises(v.SampleHold) as caught:
            v.inspect(raw)
        self.assertEqual(code, caught.exception.code)
        
    def test_01_baseline_ten_rows(self):
        issues, summary = v.inspect(SAMPLE.read_bytes())
        self.assertEqual(summary["record_count"], 10)
        self.assertEqual(summary["status"], "REVIEW_REQUIRED")
        self.assertEqual(summary["issue_count"], 6)
        self.assertEqual(summary["gate_status"], {
            "G1_STRUCTURE":"PASS", "G2_REDACTION":"PASS",
            "G3_UNIQUE_ID":"FAIL", "G4_DATE_CURRENCY":"FAIL",
            "G5_AMOUNT_RECONCILIATION":"FAIL"
        })

    def test_02_six_known_issue_codes(self):
        _, report = v.inspect(SAMPLE.read_bytes())
        self.assertEqual(report["issue_code_counts"], {
            "AMOUNT_MISMATCH": 1, "DUPLICATE_INVOICE_ID": 1,
            "INVALID_DATE": 1, "INVALID_SUBTOTAL": 2,
            "UNSUPPORTED_CURRENCY": 1
        })

    def test_03_issue_lines_and_no_source_ids(self):
        issues, summary = v.inspect(SAMPLE.read_bytes())
        output = issues.decode("utf-8")
        self.assertEqual(len(output.splitlines()), 7)
        self.assertTrue(output.startswith("csv_line,gate,issue_code\n"))
        self.assertNotIn("FICT-", output)
        self.assertNotIn("2026-", output)
        self.assertEqual(summary["issues_csv_sha256"], hashlib.sha256(issues).hexdigest())

    def test_04_clean_repaired_fictional_rows_pass(self):
        issues, summary = v.inspect(clean())
        self.assertEqual(summary["status"], "PASS")
        self.assertEqual(summary["issue_count"], 0)
        self.assertTrue(all(x == "PASS" for x in summary["gate_status"].values()))
        self.assertEqual(issues, b"csv_line,gate,issue_code\n")

    def test_05_invoice_id_duplicates_flagged(self):
        _, summary = v.inspect(modified(10, "invoice_id", "FICT-001"))
        self.assertEqual(summary["issue_code_counts"]["DUPLICATE_INVOICE_ID"], 2)

    def test_06_invalid_calendar_day_flagged(self):
        _, summary = v.inspect(modified(4, "invoice_date", "2026-02-30"))
        self.assertEqual(summary["issue_code_counts"]["INVALID_DATE"], 1)

    def test_07_valid_leap_day(self):
        self.assertEqual(v.inspect(clean())[1]["issue_code_counts"], {})

    def test_08_wrong_date_layout(self):
        _, summary = v.inspect(modified(1, "invoice_date", "01/12/2026"))
        self.assertEqual(summary["issue_code_counts"]["INVALID_DATE"], 2)

    def test_09_lowercase_currency(self):
        _, summary = v.inspect(modified(1, "currency", "usd"))
        self.assertEqual(summary["issue_code_counts"]["UNSUPPORTED_CURRENCY"], 2)

    def test_10_three_letter_unknown_currency(self):
        _, summary = v.inspect(modified(1, "currency", "AAA"))
        self.assertIn("UNSUPPORTED_CURRENCY", summary["issue_code_counts"])

    def test_11_mismatch_cents(self):
        _, summary = v.inspect(modified(1, "total", "12.01"))
        self.assertEqual(summary["issue_code_counts"]["AMOUNT_MISMATCH"], 2)

    def test_12_too_many_decimals(self):
        _, summary = v.inspect(modified(1, "subtotal", "10.000"))
        self.assertEqual(summary["issue_code_counts"]["INVALID_SUBTOTAL"], 3)

    def test_13_negative_not_accepted(self):
        _, summary = v.inspect(modified(1, "tax", "-2.00"))
        self.assertEqual(summary["issue_code_counts"]["INVALID_TAX"], 1)

    def test_14_scientific_not_accepted(self):
        _, summary = v.inspect(modified(1, "total", "1.2e1"))
        self.assertEqual(summary["issue_code_counts"]["INVALID_TOTAL"], 1)

    def test_15_nan_not_accepted(self):
        _, summary = v.inspect(modified(1, "total", "NaN"))
        self.assertEqual(summary["issue_code_counts"]["INVALID_TOTAL"], 1)

    def test_16_missing_amount_detected(self):
        _, summary = v.inspect(modified(1, "tax", ""))
        self.assertEqual(summary["issue_code_counts"]["INVALID_TAX"], 1)

    def test_17_duplicate_headers_hold(self):
        table = rows_of()
        table[0][1] = "invoice_id"
        self.assert_hold(raw_of(table), "EXACT_HEADER_REQUIRED")

    def test_18_unexpected_column_hold(self):
        table = rows_of()
        table[0].append("customer_name")
        for row in table[1:]:
            row.append("FICT-NAME")
        self.assert_hold(raw_of(table), "EXACT_HEADER_REQUIRED")

    def test_19_missing_column_hold(self):
        table = rows_of()
        for row in table:
            row.pop()
        self.assert_hold(raw_of(table), "EXACT_HEADER_REQUIRED")

    def test_20_extra_cell_hold(self):
        table = rows_of()
        table[3].append("surplus")
        self.assert_hold(raw_of(table), "COLUMN_COUNT_MISMATCH")

    def test_21_short_row_hold(self):
        table = rows_of()
        table[4].pop()
        self.assert_hold(raw_of(table), "COLUMN_COUNT_MISMATCH")

    def test_22_nine_rows_hold(self):
        table = rows_of()
        table.pop()
        self.assert_hold(raw_of(table), "NOT_EXACTLY_TEN_ROWS")

    def test_23_eleven_rows_hold(self):
        table = rows_of()
        table.append(table[-1][:])
        self.assert_hold(raw_of(table), "NOT_EXACTLY_TEN_ROWS")

    def test_24_bad_utf8_hold(self):
        self.assert_hold(SAMPLE.read_bytes()+b"\xff", "EXPECTED_UTF8")

    def test_25_nul_byte_hold(self):
        self.assert_hold(SAMPLE.read_bytes()+b"\0", "BINARY_INPUT")

    def test_26_size_limit_hold(self):
        self.assert_hold(SAMPLE.read_bytes()+b" " * 70000, "OVER_SYNTHETIC_64KB")

    def test_27_spreadsheet_formula_hold(self):
        self.assert_hold(modified(1, "subtotal", "=1+1"), "SENSITIVE_OR_FORMULA_CONTENT")

    def test_28_email_like_data_hold(self):
        self.assert_hold(modified(1, "invoice_date", "person@example.org"),
                         "SENSITIVE_OR_FORMULA_CONTENT")

    def test_29_url_like_data_hold(self):
        self.assert_hold(modified(1, "currency", "https://example.org"),
                         "SENSITIVE_OR_FORMULA_CONTENT")

    def test_30_secrets_hold(self):
        self.assert_hold(modified(1, "tax", "api_key"),
                         "SENSITIVE_OR_FORMULA_CONTENT")

    def test_31_unredacted_id_hold(self):
        self.assert_hold(modified(1, "invoice_id", "CUSTOMER123"),
                         "FICTIONAL_ID_REQUIRED")

    def test_32_multiline_cell_hold(self):
        self.assert_hold(modified(1, "currency", "USD\nEUR"), "MULTILINE_OR_LONG_CELL")

    def test_33_long_cell_hold(self):
        self.assert_hold(modified(1, "currency", "A"*65), "MULTILINE_OR_LONG_CELL")

    def test_34_utf8_bom_supported(self):
        self.assertEqual(v.inspect(bytes([239,187,191])+SAMPLE.read_bytes())[1]["record_count"], 10)

    def test_35_input_unchanged_and_outputs_redacted(self):
        with tempfile.TemporaryDirectory() as td:
            src = Path(td)/"fixture.csv"
            out = Path(td)/"report"
            src.write_bytes(SAMPLE.read_bytes())
            before = v.sha(src.read_bytes())
            summary = v.run(src, out)
            self.assertEqual(before, v.sha(src.read_bytes()))
            self.assertEqual(summary["source_sha256"], before)
            rendered = (out/"summary.json").read_text("utf-8")+(out/"issues.csv").read_text("utf-8")
            self.assertNotIn("FICT-", rendered)
            self.assertNotIn("2026-12", rendered)
            self.assertFalse(json.loads((out/"summary.json").read_text())["client_contract_verified"])

    def test_36_cli_review_exit_one(self):
        with tempfile.TemporaryDirectory() as td:
            command = [sys.executable, "-B", str(HERE/"invoice_acceptance.py"),
                       str(SAMPLE), "--out", str(Path(td)/"reports")]
            p = subprocess.run(command, capture_output=True, text=True, timeout=10)
            self.assertEqual(p.returncode, 1, p.stderr)
            response = json.loads(p.stdout)
            self.assertEqual(response["status"], "REVIEW_REQUIRED")
            self.assertEqual(response["issue_count"], 6)
            self.assertFalse(response["work_may_start"])

    def test_37_cli_rejected_real_id_no_output(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root/"unsafe.csv"
            src.write_bytes(modified(1, "invoice_id", "REAL-INV-123"))
            p = subprocess.run([sys.executable, "-B", str(HERE/"invoice_acceptance.py"),
                                str(src), "--out", str(root/"reports")],
                                capture_output=True, text=True, timeout=10)
            self.assertEqual(p.returncode, 2)
            self.assertIn("FICTIONAL_ID_REQUIRED", p.stdout)
            self.assertNotIn("REAL-INV-123", p.stdout)
            self.assertFalse((root/"reports").exists())

    def test_38_cli_clean_exit_zero(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root/"clean.csv"
            src.write_bytes(clean())
            p = subprocess.run([sys.executable, "-B", str(HERE/"invoice_acceptance.py"),
                                str(src), "--out", str(root/"reports")],
                                capture_output=True, text=True, timeout=10)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertEqual(json.loads(p.stdout)["status"], "PASS")

    def test_39_output_cannot_overwrite_input(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            src = root/"issues.csv"
            src.write_bytes(clean())
            with self.assertRaises(v.SampleHold):
                v.run(src, root)

    def test_40_no_funding_or_buyer_claims(self):
        _, summary = v.inspect(SAMPLE.read_bytes())
        for field in ("client_contract_verified", "payment_verified",
                      "work_may_start", "real_invoice_used"):
            self.assertFalse(summary[field])
        self.assertFalse(summary["raw_values_in_output"])


    def test_41_matrix_matches_all_ten_rows_and_five_gates(self):
        issues, summary = v.inspect(SAMPLE.read_bytes())
        by_line = {}
        for record in list(csv.DictReader(io.StringIO(issues.decode("utf-8")))):
            by_line.setdefault(int(record["csv_line"]), []).append(record)
        matrix_path = HERE / "C04_ACCEPTANCE_MATRIX.csv"
        with matrix_path.open(encoding="utf-8", newline="") as stream:
            matrix = list(csv.DictReader(stream))
        self.assertEqual(len(matrix), 10)
        self.assertEqual(len(v.GATES), 5)
        for i, record in enumerate(matrix, start=1):
            with self.subTest(invoice_row=i):
                self.assertEqual(int(record["record_no"]), i)
                found = by_line.get(i + 1, [])
                expected = record["expected_issue_code"]
                self.assertEqual(sorted(x["issue_code"] for x in found),
                                 [] if expected == "NONE" else [expected])
                for gate in v.GATES:
                    self.assertEqual(record[gate],
                                     "FAIL" if any(x["gate"] == gate for x in found) else "PASS")
        self.assertEqual(summary["issue_count"], 6)

    def test_42_matrix_is_fictional_and_has_no_personal_columns(self):
        with (HERE / "C04_ACCEPTANCE_MATRIX.csv").open(encoding="utf-8", newline="") as f:
            matrix = list(csv.DictReader(f))
        self.assertEqual(set(matrix[0]), {"record_no", "fictional_invoice_id",
                             *v.GATES, "expected_issue_code"})
        self.assertTrue(all(v.ID_PATTERN.fullmatch(x["fictional_invoice_id"]) for x in matrix))
        self.assertFalse(any("@" in str(value) or "http" in str(value)
                             for row in matrix for value in row.values()))

if __name__ == "__main__":
    unittest.main(verbosity=2)
