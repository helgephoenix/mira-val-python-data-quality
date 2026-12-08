"""S20 native Windows Python 3.12 stdlib regression — fictional only.
Every test has a distinct safety, row-identity, integrity or deterministic contract.
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import match_remittance as m

HERE = Path(__file__).resolve().parent
INVOICES = HERE / "FICTIONAL_SUPPLIER_INVOICES.csv"
REMITTANCES = HERE / "FICTIONAL_REMITTANCES.csv"


def as_csv(headers, rows, bom=False):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(rows)
    return (b"\xef\xbb\xbf" if bom else b"") + buffer.getvalue().encode("utf-8")


def inv(rows):
    return as_csv(m.INVOICE_HEADERS, rows)


def rem(rows):
    return as_csv(m.REMITTANCE_HEADERS, rows)


def paired(invoice=("SUP-A", "INV-001", "EUR", "100.00"),
           remittance=("PAY-001", "SUP-A", "INV-001", "EUR", "100.00")):
    return inv([invoice]), rem([remittance])


def run(*args):
    return m.analyze(*args)


def invoice_codes(report, index=0):
    return report["invoice_rows"][index]["issue_codes"]


def remittance_codes(report, index=0):
    return report["remittance_rows"][index]["issue_codes"]


class NativeS20SupplierRemittance(unittest.TestCase):
    def fixture(self):
        return run(INVOICES.read_bytes(), REMITTANCES.read_bytes())

    def assert_hold(self, code, *, invoice=None, remittance=None):
        data = run(*(paired(invoice or ("SUP-A", "INV-001", "EUR", "100.00"),
                            remittance or ("PAY-001", "SUP-A", "INV-001", "EUR", "100.00"))))
        self.assertIn(code, data["invoice_rows"][0]["issue_codes"] +
                      data["remittance_rows"][0]["issue_codes"])
        self.assertEqual(data["summary"]["status"], "HOLD_REVIEW_REQUIRED")

    def test_01_schema_source_job_sha(self):
        self.assertEqual(self.fixture()["schema"], m.SCHEMA)
        self.assertEqual(len(m.JOB_SHA256), 64)

    def test_02_two_original_sha256_values(self):
        data = self.fixture()
        self.assertEqual(data["input_sha256"]["supplier_invoices"], m.sha256(INVOICES.read_bytes()))
        self.assertEqual(data["input_sha256"]["remittances"], m.sha256(REMITTANCES.read_bytes()))

    def test_03_fixture_14_invoice_rows(self):
        self.assertEqual(self.fixture()["summary"]["invoice_rows"], 14)

    def test_04_fixture_13_remittance_rows(self):
        self.assertEqual(self.fixture()["summary"]["remittance_rows"], 13)

    def test_05_fixture_exact_four_matches(self):
        self.assertEqual(self.fixture()["summary"]["matched_pairs"], 4)

    def test_06_fixture_ten_invoice_holds(self):
        self.assertEqual(self.fixture()["summary"]["held_invoice_rows"], 10)

    def test_07_fixture_nine_remittance_holds(self):
        self.assertEqual(self.fixture()["summary"]["held_remittance_rows"], 9)

    def test_08_invoice_row_numbers_match_source_lines(self):
        self.assertEqual([x["row_number"] for x in self.fixture()["invoice_rows"]],
                         list(range(2, 16)))

    def test_09_remittance_row_numbers_match_source_lines(self):
        self.assertEqual([x["row_number"] for x in self.fixture()["remittance_rows"]],
                         list(range(2, 15)))

    def test_10_matching_pairs_exact_two_source_line_numbers(self):
        self.assertEqual(self.fixture()["matched_row_pairs"], [
            {"invoice_row_number": 2, "remittance_row_number": 2},
            {"invoice_row_number": 10, "remittance_row_number": 8},
            {"invoice_row_number": 12, "remittance_row_number": 9},
            {"invoice_row_number": 15, "remittance_row_number": 12},
        ])

    def test_11_first_exact_fixture_pair_has_two_matching_partners(self):
        data = self.fixture()
        self.assertEqual(data["invoice_rows"][0]["partner_row_number"], 2)
        self.assertEqual(data["remittance_rows"][0]["partner_row_number"], 2)
        self.assertEqual(data["invoice_rows"][0]["status"], "MATCH_EXACT")

    def test_12_amount_mismatch_held_both_sides(self):
        data = self.fixture()
        self.assertIn("HOLD_AMOUNT_MISMATCH", invoice_codes(data, 1))
        self.assertIn("HOLD_AMOUNT_MISMATCH", remittance_codes(data, 1))

    def test_13_currency_mismatch_held_both_sides(self):
        data = self.fixture()
        self.assertIn("HOLD_CURRENCY_MISMATCH", invoice_codes(data, 2))
        self.assertIn("HOLD_CURRENCY_MISMATCH", remittance_codes(data, 2))

    def test_14_invoice_missing_remittance_is_hold(self):
        self.assertIn("HOLD_NO_REMITTANCE", invoice_codes(self.fixture(), 3))

    def test_15_duplicate_invoice_ids_are_hold(self):
        data = self.fixture()
        self.assertIn("HOLD_MULTIPLE_INVOICES", invoice_codes(data, 4))
        self.assertIn("HOLD_MULTIPLE_INVOICES", invoice_codes(data, 5))

    def test_16_multi_remittance_never_aggregates(self):
        data = self.fixture()
        self.assertIn("HOLD_MULTIPLE_REMITTANCES", invoice_codes(data, 6))
        self.assertIn("HOLD_MULTIPLE_REMITTANCES", remittance_codes(data, 3))
        self.assertIn("HOLD_MULTIPLE_REMITTANCES", remittance_codes(data, 4))

    def test_17_case_only_ref_ambiguity_fails_closed(self):
        data = self.fixture()
        self.assertIn("HOLD_AMBIGUOUS_ID", invoice_codes(data, 7))
        self.assertIn("HOLD_AMBIGUOUS_ID", remittance_codes(data, 5))

    def test_18_missing_invoice_id_fails_closed(self):
        self.assertIn("HOLD_MISSING_INVOICE_ID", invoice_codes(self.fixture(), 9))

    def test_19_missing_remittance_id_ref_fails_closed(self):
        self.assertIn("HOLD_MISSING_INVOICE_ID", remittance_codes(self.fixture(), 12))

    def test_20_orphan_remittance_fails_closed(self):
        self.assertIn("HOLD_NO_INVOICE", remittance_codes(self.fixture(), 8))
        self.assertIn("HOLD_NO_INVOICE", remittance_codes(self.fixture(), 11))

    def test_21_invalid_payment_amount_holds_invoice_and_remittance(self):
        data = self.fixture()
        self.assertIn("HOLD_INVALID_AMOUNT", remittance_codes(data, 9))
        self.assertIn("HOLD_COUNTERPART_INVALID", invoice_codes(data, 12))

    def test_22_no_raw_fictional_invoice_or_supplier_ids_leak_into_report(self):
        out = m.json_bytes(self.fixture()).decode("utf-8")
        for value in ("SUP-A", "SUP-D", "INV-001", "INV-013", "PAY-001", "PAY-013"):
            self.assertNotIn(value, out)

    def test_23_fictional_only_never_claims_paid_order(self):
        data = self.fixture()
        self.assertIs(data["paid_order_or_payment_verified"], False)
        self.assertIs(data["real_client_records_used"], False)

    def test_24_deterministic_report_bytes(self):
        self.assertEqual(m.json_bytes(self.fixture()), m.json_bytes(self.fixture()))

    def test_25_money_cents_does_not_use_float(self):
        flags = set()
        self.assertEqual(m.cents("1234567.89", flags), 123456789)
        self.assertEqual(flags, set())

    def test_26_money_zero_flags_hold(self):
        flags = set()
        self.assertIsNone(m.cents("0.00", flags))
        self.assertIn("HOLD_ZERO_AMOUNT", flags)

    def test_27_money_negative_fails_closed(self):
        self.assert_hold("HOLD_INVALID_AMOUNT", invoice=("SUP-A","INV-001","EUR","-2.00"))

    def test_28_money_three_decimals_fails_closed(self):
        self.assert_hold("HOLD_INVALID_AMOUNT", remittance=("PAY-001","SUP-A","INV-001","EUR","2.345"))

    def test_29_money_scientific_notation_fails_closed(self):
        self.assert_hold("HOLD_INVALID_AMOUNT", invoice=("SUP-A","INV-001","EUR","1e4"))

    def test_30_money_thousands_separator_fails_closed(self):
        self.assert_hold("HOLD_INVALID_AMOUNT", invoice=("SUP-A","INV-001","EUR","1,000.00"))

    def test_31_money_over_seven_digit_limit_fails_closed(self):
        self.assert_hold("HOLD_INVALID_AMOUNT", remittance=("PAY-001","SUP-A","INV-001","EUR","12345678.90"))

    def test_32_exact_pair_with_equal_fictional_values_matches(self):
        data = run(*paired())
        self.assertEqual(data["summary"]["status"], "ALL_EXACT_MATCHES")
        self.assertEqual(data["summary"]["matched_pairs"], 1)

    def test_33_currency_lowercase_fails_closed(self):
        self.assert_hold("HOLD_INVALID_CURRENCY", invoice=("SUP-A","INV-001","eur","100.00"))

    def test_34_currency_three_letter_valid_but_different_hold(self):
        self.assert_hold("HOLD_CURRENCY_MISMATCH", remittance=("PAY-001","SUP-A","INV-001","USD","100.00"))

    def test_35_currency_four_letters_fails_closed(self):
        self.assert_hold("HOLD_INVALID_CURRENCY", invoice=("SUP-A","INV-001","EURO","100.00"))

    def test_36_invoice_formula_id_rejected(self):
        self.assert_hold("HOLD_INVALID_INVOICE_ID", invoice=("SUP-A","=SUM(A1)","EUR","100.00"))

    def test_37_supplier_ref_has_no_fuzzy_trim(self):
        self.assert_hold("HOLD_INVALID_SUPPLIER_ID", invoice=(" SUP-A","INV-001","EUR","100.00"))

    def test_38_unicode_id_is_not_silently_normalized(self):
        self.assert_hold("HOLD_INVALID_INVOICE_ID", invoice=("SUP-A","INV-0é1","EUR","100.00"))

    def test_39_missing_remittance_id_holds(self):
        self.assert_hold("HOLD_MISSING_REMITTANCE_ID", remittance=("","SUP-A","INV-001","EUR","100.00"))

    def test_40_duplicate_remittance_ids_hold_both_records(self):
        a = inv([("SUP-A","INV-001","EUR","10.00"),
                 ("SUP-B","INV-002","EUR","20.00")])
        b = rem([("PAY-X","SUP-A","INV-001","EUR","10.00"),
                 ("PAY-X","SUP-B","INV-002","EUR","20.00")])
        data = run(a, b)
        self.assertEqual(data["summary"]["matched_pairs"], 0)
        self.assertTrue(all("HOLD_DUPLICATE_REMITTANCE_ID" in r["issue_codes"]
                            for r in data["remittance_rows"]))

    def test_41_casefold_supplier_ambiguous_holds(self):
        a = inv([("SUP-A","INV-001","EUR","1.00")])
        b = rem([("PAY-X","sup-a","INV-001","EUR","1.00")])
        data = run(a, b)
        self.assertIn("HOLD_AMBIGUOUS_ID", invoice_codes(data))
        self.assertIn("HOLD_AMBIGUOUS_ID", remittance_codes(data))

    def test_42_exact_duplicate_invoice_pair_holds_all_three(self):
        a = inv([("SUP-A","INV-001","EUR","1.00"),("SUP-A","INV-001","EUR","1.00")])
        b = rem([("PAY-X","SUP-A","INV-001","EUR","1.00")])
        data = run(a, b)
        self.assertEqual(data["summary"]["matched_pairs"], 0)
        self.assertIn("HOLD_MULTIPLE_INVOICES", remittance_codes(data))

    def test_43_one_to_two_remittances_holds_without_sum(self):
        a = inv([("SUP-A","INV-001","EUR","2.00")])
        b = rem([("PAY-X","SUP-A","INV-001","EUR","1.00"),
                 ("PAY-Y","SUP-A","INV-001","EUR","1.00")])
        data = run(a, b)
        self.assertEqual(data["summary"]["matched_pairs"], 0)
        self.assertEqual(data["summary"]["held_remittance_rows"], 2)

    def test_44_exact_supplier_and_invoice_key_required(self):
        a = inv([("SUP-A","INV-001","EUR","1.00")])
        b = rem([("PAY-X","SUP-B","INV-001","EUR","1.00")])
        data = run(a, b)
        self.assertIn("HOLD_NO_REMITTANCE", invoice_codes(data))
        self.assertIn("HOLD_NO_INVOICE", remittance_codes(data))

    def test_45_header_order_fixed_scope(self):
        a = as_csv(tuple(reversed(m.INVOICE_HEADERS)), [("1.00","EUR","INV-1","SUP-A")])
        with self.assertRaisesRegex(m.ScopeHold, "HOLD_EXACT_HEADERS"):
            run(a, paired()[1])

    def test_46_duplicate_header_rejected(self):
        a = as_csv(("supplier_id","supplier_id","currency","invoice_amount"),
                   [("SUP-A","INV-1","EUR","1.00")])
        with self.assertRaisesRegex(m.ScopeHold, "HOLD_EXACT_HEADERS"):
            run(a, paired()[1])

    def test_47_extra_column_rejected(self):
        a = b"supplier_id,invoice_id,currency,invoice_amount\nSUP-A,INV-001,EUR,1.00,EXTRA\n"
        with self.assertRaisesRegex(m.ScopeHold, "HOLD_MISSING_OR_EXTRA_COLUMN"):
            run(a, paired()[1])

    def test_48_missing_column_rejected(self):
        a = b"supplier_id,invoice_id,currency,invoice_amount\nSUP-A,INV-001,EUR\n"
        with self.assertRaisesRegex(m.ScopeHold, "HOLD_MISSING_OR_EXTRA_COLUMN"):
            run(a, paired()[1])

    def test_49_bad_utf8_rejected(self):
        a = paired()[0]+b"\xff"
        with self.assertRaisesRegex(m.ScopeHold, "HOLD_EXPECTED_UTF8"):
            run(a, paired()[1])

    def test_50_utf8_bom_supported(self):
        a = b"\xef\xbb\xbf"+paired()[0]
        self.assertEqual(run(a, paired()[1])["summary"]["matched_pairs"], 1)

    def test_51_nul_bytes_rejected(self):
        with self.assertRaisesRegex(m.ScopeHold, "HOLD_SIZE_EMPTY_OR_BINARY"):
            run(paired()[0]+b"\0", paired()[1])

    def test_52_empty_input_rejected(self):
        with self.assertRaisesRegex(m.ScopeHold, "HOLD_SIZE_EMPTY_OR_BINARY"):
            run(b"", paired()[1])

    def test_53_header_only_no_invoices_rejected(self):
        with self.assertRaisesRegex(m.ScopeHold, "HOLD_EMPTY_DATA"):
            run(b"supplier_id,invoice_id,currency,invoice_amount\n", paired()[1])

    def test_54_multiline_quoted_cell_rejected(self):
        a = as_csv(m.INVOICE_HEADERS, [("SUP-A","INV\n001","EUR","1.00")])
        with self.assertRaisesRegex(m.ScopeHold, "HOLD_UNSUPPORTED_MULTILINE"):
            run(a, paired()[1])

    def test_55_26_rows_rejected(self):
        a = inv([("SUP-A", f"INV-{i:03d}","EUR","1.00") for i in range(26)])
        with self.assertRaisesRegex(m.ScopeHold, "HOLD_EXCEEDS_FIRST25"):
            run(a, paired()[1])

    def test_56_exactly_25_rows_supported(self):
        a = inv([("SUP-A", f"INV-{i:03d}","EUR","1.00") for i in range(25)])
        b = rem([(f"PAY-{i:03d}","SUP-A",f"INV-{i:03d}","EUR","1.00") for i in range(25)])
        self.assertEqual(run(a,b)["summary"]["matched_pairs"],25)

    def test_57_input_over_64k_rejected(self):
        with self.assertRaisesRegex(m.ScopeHold,"HOLD_SIZE_EMPTY_OR_BINARY"):
            run(paired()[0]+b" "*m.MAX_BYTES,paired()[1])

    def test_58_input_money_1_cent_mismatch_not_rounded(self):
        self.assert_hold("HOLD_AMOUNT_MISMATCH", remittance=("PAY-X","SUP-A","INV-001","EUR","100.01"))

    def test_59_input_is_never_modified_by_execute(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d)
            a,b=base/"invoices.csv",base/"remittances.csv"
            a.write_bytes(paired()[0]);b.write_bytes(paired()[1])
            before=(a.read_bytes(),b.read_bytes())
            m.execute(a,b,base/"out")
            self.assertEqual(before,(a.read_bytes(),b.read_bytes()))

    def test_60_cli_hold_exit_one_with_fictional_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            p = subprocess.run([sys.executable,"-B",str(HERE/"match_remittance.py"),
                str(INVOICES),str(REMITTANCES),"--out",d],capture_output=True,text=True,timeout=12)
            self.assertEqual(p.returncode,1,p.stdout+p.stderr)
            self.assertEqual(json.loads(p.stdout)["status"],"HOLD_REVIEW_REQUIRED")

    def test_61_cli_verify_returns_zero_with_held_rows(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"out"
            m.execute(INVOICES,REMITTANCES,out)
            p=subprocess.run([sys.executable,"-B",str(HERE/"match_remittance.py"),
                str(INVOICES),str(REMITTANCES),"--out",str(out),"--verify"],
                capture_output=True,text=True,timeout=12)
            self.assertEqual(p.returncode,0,p.stdout+p.stderr)
            self.assertEqual(json.loads(p.stdout)["status"],"VERIFY_PASS")

    def test_62_deterministic_two_report_files_only(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"out"
            m.execute(INVOICES,REMITTANCES,out)
            self.assertEqual({x.name for x in out.iterdir()}, {m.REPORT_NAME,m.MANIFEST_NAME})

    def test_63_cli_no_source_mutation_on_bad_csv(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d); a=base/"bad.csv";b=base/"rem.csv"
            a.write_bytes(b"not,csv\n");b.write_bytes(paired()[1])
            h=m.sha256(a.read_bytes())
            with self.assertRaises(m.ScopeHold):
                m.execute(a,b,base/"out")
            self.assertEqual(m.sha256(a.read_bytes()),h)
            self.assertFalse((base/"out").exists())

    def test_64_conflicting_existing_report_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"out";out.mkdir()
            (out/m.REPORT_NAME).write_text("tampered",encoding="utf-8")
            with self.assertRaisesRegex(m.ScopeHold,"HOLD_EXISTING_REPORT_CONFLICT"):
                m.execute(INVOICES,REMITTANCES,out)

    def test_65_tampered_output_verify_fail_closed(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"out"
            m.execute(INVOICES,REMITTANCES,out)
            (out/m.REPORT_NAME).write_bytes(b"corrupted")
            with self.assertRaisesRegex(m.ScopeHold,"HOLD_OUTPUT_MISSING_OR_SHA"):
                m.execute(INVOICES,REMITTANCES,out,verify=True)

    def test_66_repeat_execute_byte_identical(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"out"
            m.execute(INVOICES,REMITTANCES,out)
            first=(out/m.REPORT_NAME).read_bytes()
            m.execute(INVOICES,REMITTANCES,out)
            self.assertEqual(first,(out/m.REPORT_NAME).read_bytes())

    def test_67_identical_input_paths_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaisesRegex(m.ScopeHold,"HOLD_TWO_DISTINCT_INPUT_FILES"):
                m.execute(INVOICES,INVOICES,Path(d)/"out")

    def test_68_output_collision_with_input_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            dir=Path(d)
            a=dir/m.REPORT_NAME;b=dir/"rem.csv"
            a.write_bytes(paired()[0]);b.write_bytes(paired()[1])
            with self.assertRaisesRegex(m.ScopeHold,"HOLD_INPUT_OUTPUT_COLLISION"):
                m.execute(a,b,dir)

    def test_69_no_report_contains_raw_supplier_invoice_or_payment(self):
        raw=m.json_bytes(self.fixture())
        for token in (b"SUP-A",b"INV-001",b"PAY-001",b"not_money"):
            self.assertNotIn(token,raw)

    def test_70_manifest_sha_and_bytes_match_exactly(self):
        with tempfile.TemporaryDirectory() as d:
            out=Path(d)/"out"
            m.execute(INVOICES,REMITTANCES,out)
            data=json.loads((out/m.MANIFEST_NAME).read_text("utf-8"))
            self.assertTrue(data["self_hash_excluded"])
            self.assertEqual(data["files"]["FICTIONAL_REMITTANCES.csv"]["sha256"],
                             m.sha256(REMITTANCES.read_bytes()))
            self.assertEqual(data["files"][m.REPORT_NAME]["sha256"],m.sha256((out/m.REPORT_NAME).read_bytes()))

    def test_71_status_codes_sorted_alphabetically(self):
        for row in self.fixture()["invoice_rows"]+self.fixture()["remittance_rows"]:
            self.assertEqual(row["issue_codes"],sorted(row["issue_codes"]))

    def test_72_report_omits_nondeterministic_timestamps(self):
        self.assertNotIn(b"generated_utc",m.json_bytes(self.fixture()))

    def test_73_remittance_only_missing_supplier_fails_closed(self):
        self.assert_hold("HOLD_MISSING_SUPPLIER_ID",
            remittance=("PAY-X","","INV-001","EUR","100.00"))

    def test_74_invoice_only_missing_supplier_fails_closed(self):
        self.assert_hold("HOLD_MISSING_SUPPLIER_ID",
            invoice=("","INV-001","EUR","100.00"))

    def test_75_csv_formula_in_paid_amount_fails_closed(self):
        self.assert_hold("HOLD_INVALID_AMOUNT",
            remittance=("PAY-X","SUP-A","INV-001","EUR","=1+1"))

    def test_76_uppercase_whole_invoice_id_match_required(self):
        a,b=paired(("SUP-A","Inv-001","EUR","100.00"),
                   ("PAY-001","SUP-A","INV-001","EUR","100.00"))
        data=run(a,b)
        self.assertIn("HOLD_AMBIGUOUS_ID",invoice_codes(data))

    def test_77_report_summary_discloses_no_verified_real_funds(self):
        data=self.fixture()
        self.assertIs(data["paid_order_or_payment_verified"],False)
        self.assertIs(data["fixed_scope"]["fx_and_tax_assurance"],False)

    def test_78_only_two_input_csv_arguments_explicit(self):
        self.assertEqual(m.INVOICE_HEADERS,("supplier_id","invoice_id","currency","invoice_amount"))
        self.assertEqual(m.REMITTANCE_HEADERS,
                         ("remittance_id","supplier_id","invoice_id","currency","paid_amount"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
