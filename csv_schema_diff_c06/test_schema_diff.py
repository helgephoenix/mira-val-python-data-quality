"""C06 independent Python 3.12 stdlib tests for deterministic synthetic schema drift."""
import csv
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
import schema_diff as s

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
BEFORE = HERE / "before.csv"
AFTER = HERE / "after.csv"

def table(raw):
    return list(csv.reader(io.StringIO(raw.decode("utf-8-sig"), newline="")))

def encode(rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, lineterminator="\n")
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")

def edit(raw, row, col, value):
    data = table(raw)
    col_index = data[0].index(col)
    data[row][col_index] = value
    return encode(data)

class SchemaDiffTests(unittest.TestCase):
    def setUp(self):
        self.old = BEFORE.read_bytes()
        self.new = AFTER.read_bytes()

    def hold(self, old, new, code):
        with self.assertRaises(s.ScopeHold) as caught:
            s.inspect(old, new)
        self.assertEqual(caught.exception.code, code)

    def test_01_expected_four_schema_changes(self):
        data, info = s.inspect(self.old, self.new)
        self.assertEqual(info["status"], "DIFF_FOUND")
        self.assertEqual(info["change_count"], 4)
        self.assertEqual(info["added_columns"], ["channel", "fulfillment_status"])
        self.assertEqual(info["removed_columns"], ["status"])
        self.assertEqual(info["shared_columns"], ["order_date", "order_id", "total_usd"])
        self.assertEqual([x["change_type"] for x in info["changes"]],
                         ["ADDED", "ADDED", "REMOVED", "TYPE_CHANGED"])

    def test_02_type_drift_detected(self):
        _, info = s.inspect(self.old, self.new)
        item = [x for x in info["changes"] if x["change_type"] == "TYPE_CHANGED"]
        self.assertEqual(item, [{
            "change_type": "TYPE_CHANGED", "column": "total_usd",
            "before": "DECIMAL", "after": "MIXED"
        }])

    def test_03_deterministic_csv_and_json(self):
        a, b = s.inspect(self.old, self.new)
        c, d = s.inspect(self.old, self.new)
        self.assertEqual(a, c)
        self.assertEqual(json.dumps(b, sort_keys=True), json.dumps(d, sort_keys=True))
        self.assertNotIn("generated_utc", b)

    def test_04_sha256_source_evidence(self):
        csvdata, info = s.inspect(self.old, self.new)
        self.assertEqual(info["source_before_sha256"], hashlib.sha256(self.old).hexdigest())
        self.assertEqual(info["source_after_sha256"], hashlib.sha256(self.new).hexdigest())
        self.assertEqual(info["diff_csv_sha256"], hashlib.sha256(csvdata).hexdigest())

    def test_05_no_source_values_exposed(self):
        output, info = s.inspect(self.old, self.new)
        rendered = output.decode() + json.dumps(info)
        for value in ("FICT-001", "FICT-004", "2026-12-01", "10.00",
                      "packed", "shipped", "unknown", "web"):
            self.assertNotIn(value, rendered)
        self.assertFalse(info["cell_values_in_report"])

    def test_06_expected_csv_row_count_and_field_order(self):
        csvdata, _ = s.inspect(self.old, self.new)
        rows = list(csv.DictReader(io.StringIO(csvdata.decode())))
        self.assertEqual(len(rows), 4)
        self.assertEqual(list(rows[0]), ["change_type", "column", "before", "after"])
        self.assertEqual(rows[0]["column"], "channel")

    def test_07_identical_files_match(self):
        rows, info = s.inspect(self.old, self.old)
        self.assertEqual(info["status"], "MATCH")
        self.assertEqual(info["changes"], [])
        self.assertEqual(rows.decode(), "change_type,column,before,after\n")

    def test_08_data_value_change_without_schema_drift(self):
        after = edit(self.old, 1, "status", "revised")
        _, info = s.inspect(self.old, after)
        self.assertEqual(info["status"], "MATCH")

    def test_09_row_reorder_does_not_change_schema(self):
        data = table(self.old)
        data[1], data[4] = data[4], data[1]
        _, info = s.inspect(self.old, encode(data))
        self.assertEqual(info["status"], "MATCH")

    def test_10_row_count_change_detected(self):
        data = table(self.old)
        data.append(["FICT-005", "2026-12-05", "50.00", "new"])
        _, info = s.inspect(self.old, encode(data))
        self.assertEqual([x["change_type"] for x in info["changes"]], ["ROW_COUNT_CHANGED"])

    def test_11_common_column_order_detected(self):
        data = table(self.old)
        data[0][1], data[0][2] = data[0][2], data[0][1]
        for row in data[1:]:
            row[1], row[2] = row[2], row[1]
        _, info = s.inspect(self.old, encode(data))
        self.assertEqual([x["change_type"] for x in info["changes"]],
                         ["COMMON_COLUMN_ORDER_CHANGED"])

    def test_12_blank_count_drift_detected(self):
        after = edit(self.old, 2, "total_usd", "")
        _, info = s.inspect(self.old, after)
        self.assertEqual([x["change_type"] for x in info["changes"]],
                         ["BLANK_COUNT_CHANGED"])
        self.assertEqual(info["changes"][0]["before"], "0")
        self.assertEqual(info["changes"][0]["after"], "1")

    def test_13_all_blanks_inferred_empty(self):
        data = table(self.old)
        for row in data[1:]:
            row[-1] = ""
        _, info = s.inspect(self.old, encode(data))
        self.assertIn({"change_type": "TYPE_CHANGED", "column": "status",
                       "before": "TEXT", "after": "EMPTY"}, info["changes"])

    def test_14_date_type_recognized(self):
        _, profile = s.inspect(self.old, self.old)
        self.assertEqual(profile["change_count"], 0)
        self.assertEqual(s.load(self.old)["column_profiles"]["order_date"]["inferred_type"], "DATE")

    def test_15_decimal_type_recognized(self):
        self.assertEqual(s.load(self.old)["column_profiles"]["total_usd"]["inferred_type"],
                         "DECIMAL")

    def test_16_iso_invalid_day_rejected(self):
        self.hold(self.old, edit(self.new, 1, "order_date", "2026-02-29"),
                  "INVALID_ISO_DATE")

    def test_17_unknown_scientific_not_decimal(self):
        self.hold(self.old, edit(self.new, 1, "total_usd", "1e12"),
                  "UNSAFE_OR_UNSUPPORTED_CELL")

    def test_18_duplicate_header_rejected(self):
        data = table(self.old)
        data[0][-1] = "total_usd"
        self.hold(self.old, encode(data), "DUPLICATE_HEADER")

    def test_19_missing_order_id_header_rejected(self):
        data = table(self.old)
        data[0][0] = "identifier"
        self.hold(self.old, encode(data), "FICTIONAL_ORDER_ID_COLUMN_REQUIRED")

    def test_20_sensitive_header_rejected(self):
        data = table(self.old)
        data[0][-1] = "customer_name"
        self.hold(self.old, encode(data), "UNSAFE_HEADER")

    def test_21_ragged_row_rejected(self):
        data = table(self.old)
        data[3].pop()
        self.hold(self.old, encode(data), "RAGGED_ROW")

    def test_22_utf8_bom_supported(self):
        out, result = s.inspect(bytes([239,187,191]) + self.old,
                                bytes([239,187,191]) + self.new)
        self.assertEqual(result["change_count"], 4)
        self.assertEqual(len(out.decode().splitlines()), 5)

    def test_23_invalid_utf8_rejected(self):
        self.hold(self.old, self.new + b"\xff", "EXPECTED_UTF8")

    def test_24_binary_rejected(self):
        self.hold(self.old + b"\x00", self.new, "BINARY_INPUT")

    def test_25_oversize_rejected(self):
        self.hold(self.old + b" " * 33000, self.new, "FILE_EXCEEDS_32KB")

    def test_26_excessive_rows_rejected(self):
        data = table(self.old)
        for number in range(5, 23):
            data.append(["FICT-" + str(number).zfill(3), "2026-12-05", "5.00", "new"])
        self.hold(self.old, encode(data), "TOO_MANY_ROWS")

    def test_27_excessive_columns_rejected(self):
        data = table(self.old)
        data[0] += ["extra" + str(k) for k in range(1, 10)]
        for row in data[1:]:
            row += ["new"] * 9
        self.hold(self.old, encode(data), "TOO_MANY_COLUMNS")

    def test_28_formula_like_cell_rejected(self):
        self.hold(self.old, edit(self.new, 1, "total_usd", "=IMPORTXML()"), "UNSAFE_CELL")

    def test_29_email_like_cell_rejected(self):
        self.hold(self.old, edit(self.new, 1, "channel", "person@example.org"),
                  "UNSAFE_CELL")

    def test_30_http_like_cell_rejected(self):
        self.hold(self.old, edit(self.new, 1, "channel", "https://example.org"),
                  "UNSAFE_CELL")

    def test_31_unredacted_id_rejected(self):
        self.hold(self.old, edit(self.new, 1, "order_id", "PERSON-001"),
                  "FICTIONAL_ID_REQUIRED")

    def test_32_duplicate_fictional_id_rejected(self):
        self.hold(self.old, edit(self.new, 2, "order_id", "FICT-001"),
                  "DUPLICATE_FICTIONAL_ID")

    def test_33_multiline_cell_rejected(self):
        self.hold(self.old, edit(self.new, 1, "channel", "a\nb"), "UNSAFE_CELL")

    def test_34_no_customer_or_funding_claims(self):
        _, out = s.inspect(self.old, self.new)
        for key in ("buyer_verified", "funding_verified",
                    "work_may_start", "guarantee_of_import_success"):
            self.assertIs(out[key], False)

    def test_35_input_unchanged_after_run_and_reports(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            before, after = root / "input1.csv", root / "input2.csv"
            before.write_bytes(self.old)
            after.write_bytes(self.new)
            outdir = root / "out"
            result = s.run(before, after, outdir)
            self.assertEqual(result["change_count"], 4)
            self.assertEqual(before.read_bytes(), self.old)
            self.assertEqual(after.read_bytes(), self.new)
            self.assertEqual((outdir / "schema_diff.csv").read_bytes(),
                             s.inspect(self.old, self.new)[0])
            self.assertEqual(json.loads((outdir / "schema_diff.json").read_text())["status"],
                             "DIFF_FOUND")

    def test_36_cli_diff_exit_one(self):
        with tempfile.TemporaryDirectory() as td:
            command = [sys.executable, "-B", str(HERE / "schema_diff.py"),
                       str(BEFORE), str(AFTER), "--out", str(Path(td) / "reports")]
            proc = subprocess.run(command, capture_output=True, text=True, timeout=10)
            self.assertEqual(proc.returncode, 1, proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["change_count"], 4)
            self.assertTrue((Path(td) / "reports" / "schema_diff.json").exists())

    def test_37_cli_match_exit_zero(self):
        with tempfile.TemporaryDirectory() as td:
            command = [sys.executable, "-B", str(HERE / "schema_diff.py"),
                       str(BEFORE), str(BEFORE), "--out", str(Path(td) / "reports")]
            proc = subprocess.run(command, capture_output=True, text=True, timeout=10)
            self.assertEqual(proc.returncode, 2)  # same physical file must HOLD
            self.assertIn("FILES_MUST_BE_DISTINCT", proc.stdout)
            copy = Path(td) / "duplicate.csv"
            copy.write_bytes(self.old)
            command[4] = str(copy)
            proc = subprocess.run(command, capture_output=True, text=True, timeout=10)
            self.assertEqual(proc.returncode, 0)
            self.assertEqual(json.loads(proc.stdout)["status"], "MATCH")

    def test_38_cli_nonexistent_file_holds_without_output(self):
        with tempfile.TemporaryDirectory() as td:
            command = [sys.executable, "-B", str(HERE / "schema_diff.py"),
                       str(BEFORE), str(Path(td) / "absent.csv"),
                       "--out", str(Path(td) / "reports")]
            proc = subprocess.run(command, capture_output=True, text=True, timeout=10)
            self.assertEqual(proc.returncode, 2)
            self.assertFalse((Path(td) / "reports").exists())
            self.assertNotIn("FICT-", proc.stdout)

    def test_39_120_word_unsent_buyer_quote(self):
        quote = (HERE / "C06_UNSENT_BUYER_QUOTE_120_WORDS.txt").read_text("utf-8")
        self.assertEqual(len(quote.split()), 120)
        self.assertIn("UNSENT", quote)
        self.assertIn("funded", quote)
        self.assertIn("not a guarantee", quote)
        self.assertIn("USD 59", quote)

    def test_40_invoice_readme_has_exact_three_acceptance_gates(self):
        doc = (REPO / "invoice_reconciliation_pilot" / "README.md").read_text("utf-8")
        for marker in ("Invoice acceptance gate 1", "Invoice acceptance gate 2",
                       "Invoice acceptance gate 3"):
            self.assertIn(marker, doc)

if __name__ == "__main__":
    unittest.main(verbosity=2)
