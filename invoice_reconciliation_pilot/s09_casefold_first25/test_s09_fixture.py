"""S09 independent native Python3.12 positive/negative invoice collision regression.
Synthetic 25-row pack, source-pinned to GitHub-owned original validator.
"""
from __future__ import annotations
import collections,csv,hashlib,io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from . import s09_fixture as f

def sample(ids):
    rows=[]
    for i,ident in enumerate(ids,start=1):
        rows.append({"invoice_id":ident,"invoice_date":"2026-12-01",
          "currency":"EUR","subtotal":"10.00","tax":"1.90","total":"11.90"})
    return f.csv_bytes(rows,f.FIELDNAMES)
def log_rows():
    return list(csv.DictReader(io.StringIO(
        (f.HERE/"s09_row_decisions_25.csv").read_text("utf-8"))))
def codes(method,raw):
    return method.analyze(raw)[1]

class S09CasefoldTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files,cls.summary=f.calculate()
        cls.rows=f.fixture()
        cls.original=cls.files[f.INPUT_NAME]
        cls.candidate=cls.files["s09_candidate_25.csv"]
        cls.audit=list(csv.DictReader(io.StringIO(cls.files[
            "s09_row_decisions_25.csv"].decode("utf-8"))))
        cls.manifest=json.loads((f.HERE/"s09_manifest_sha256.json").read_text("utf-8"))

    def test_01_owner_sha(self):
        self.assertEqual(f.JOB,"4253ccb4cd041350d3b7d3df33ab164391e4c7e87e5326385c9f6b553fc40dd9")
    def test_02_original_blob_pinned(self):
        self.assertEqual(f.source_guard()["baseline_git_blob_sha1"],f.PUBLISHED_GIT_BLOB)
    def test_03_original_file_sha_pinned(self):
        self.assertEqual(f.source_guard()["baseline_sha256"],f.PUBLISHED_SHA)
    def test_04_improved_source_sha_pinned(self):
        self.assertEqual(f.source_guard()["improved_sha256"],f.IMPROVED_SHA)
    def test_05_six_invoice_columns(self):
        self.assertEqual(f.FIELDNAMES,["invoice_id","invoice_date","currency","subtotal","tax","total"])
    def test_06_old_misses_casefold_collision(self):
        self.assertEqual(codes(f.baseline,sample(["FICT-100","fict-100"])),[])
    def test_07_improved_flags_casefold_collision(self):
        self.assertEqual(codes(f.improved,sample(["FICT-100","fict-100"])),[
            (3,"invoice_id_casefold_collision_review")])
    def test_08_casefold_not_false_exact_duplicate(self):
        self.assertNotIn((3,"duplicate_invoice_id"),codes(f.improved,sample(["FICT-100","fict-100"])))
    def test_09_exact_duplicate_remains_existing_issue(self):
        self.assertEqual(codes(f.improved,sample(["FICT-100","FICT-100"])),[(3,"duplicate_invoice_id")])
    def test_10_casefold_collision_reverse(self):
        self.assertIn((3,"invoice_id_casefold_collision_review"),
                      codes(f.improved,sample(["fict-100","FICT-100"])))
    def test_11_unrelated_ids_remain_clean(self):
        self.assertEqual(codes(f.improved,sample(["FICT-100","FICT-101"])),[])
    def test_12_casefold_same_id_with_surrounding_spaces_retains_old_exact(self):
        self.assertIn((3,"duplicate_invoice_id"),
                      codes(f.improved,sample(["FICT-100 ","FICT-100"])))
    def test_13_unicode_casefold_review_only(self):
        self.assertIn((3,"invoice_id_casefold_collision_review"),
                      codes(f.improved,sample(["FICT-STRASSE","fict-straße"])))
    def test_14_nonmatching_unicode_kept_distinct(self):
        self.assertEqual(codes(f.improved,sample(["FICT-MÜNCHEN","FICT-MUNCHEN"])),[])
    def test_15_no_automatic_case_change(self):
        self.assertEqual(f.improved.REQUIRED,f.baseline.REQUIRED)
    def test_16_existing_mismatch_still_fails(self):
        rows=f.fixture()
        rows[0]["total"]="1.00"
        self.assertIn((2,"subtotal_tax_total_mismatch"),
                      codes(f.improved,f.csv_bytes(rows,f.FIELDNAMES)))
    def test_17_existing_date_error_still_fails(self):
        rows=f.fixture()
        rows[0]["invoice_date"]="2026-02-30"
        self.assertIn((2,"invalid_invoice_date"),codes(f.improved,f.csv_bytes(rows,f.FIELDNAMES)))
    def test_18_existing_currency_error_still_fails(self):
        rows=f.fixture()
        rows[0]["currency"]="eur"
        self.assertIn((2,"invalid_currency_code"),codes(f.improved,f.csv_bytes(rows,f.FIELDNAMES)))
    def test_19_existing_invalid_amount_still_fails(self):
        rows=f.fixture()
        rows[0]["subtotal"]="-1.00"
        self.assertIn((2,"invalid_subtotal"),codes(f.improved,f.csv_bytes(rows,f.FIELDNAMES)))
    def test_20_fixture_exactly25(self):
        self.assertEqual(len(f.fixture()),25)
    def test_21_input_csv_exactly25(self):
        self.assertEqual(len(f.input_guard(self.original)),25)
    def test_22_original_source_copied_exactly(self):
        self.assertEqual(self.original,self.files["s09_original_byte_copy.csv"])
    def test_23_no_row_loss(self):
        self.assertEqual(self.summary["rows_candidate"],self.summary["rows_original"])
    def test_24_audit_for_each_row(self):
        self.assertEqual(len(self.audit),25)
    def test_25_audit_numbers_csv_physical(self):
        self.assertEqual([int(x["row_number"]) for x in self.audit],list(range(2,27)))
    def test_26_eight_ambiguous_holds(self):
        self.assertEqual(self.summary["hold_rows"],8)
    def test_27_six_synthetic_trimmed(self):
        self.assertEqual(self.summary["trimmed_rows"],6)
    def test_28_eleven_unchanged(self):
        self.assertEqual(self.summary["unchanged_rows"],11)
    def test_29_first_collision_both_held(self):
        self.assertEqual(self.audit[3]["decision"],"HOLD_AMBIGUOUS_KEY")
        self.assertEqual(self.audit[4]["decision"],"HOLD_AMBIGUOUS_KEY")
    def test_30_second_collision_both_held(self):
        self.assertEqual(self.audit[9]["decision"],"HOLD_AMBIGUOUS_KEY")
        self.assertEqual(self.audit[10]["decision"],"HOLD_AMBIGUOUS_KEY")
    def test_31_existing_exact_trim_collision_both_held(self):
        self.assertEqual(self.audit[6]["decision"],"HOLD_AMBIGUOUS_KEY")
        self.assertEqual(self.audit[12]["decision"],"HOLD_AMBIGUOUS_KEY")
    def test_32_last_casefold_collision_both_held(self):
        self.assertEqual(self.audit[18]["decision"],"HOLD_AMBIGUOUS_KEY")
        self.assertEqual(self.audit[19]["decision"],"HOLD_AMBIGUOUS_KEY")
    def test_33_ambiguous_rows_not_mutated(self):
        originals=f.input_guard(self.original)
        candidates=f.input_guard(self.candidate)
        for idx,r in enumerate(self.audit):
            if r["decision"]=="HOLD_AMBIGUOUS_KEY":
                self.assertEqual(originals[idx],candidates[idx])
    def test_34_trimmed_only_identifier(self):
        originals=f.input_guard(self.original)
        candidates=f.input_guard(self.candidate)
        for i,row in enumerate(self.audit):
            if row["decision"]=="APPROVED_SYNTHETIC_ASCII_TRIM":
                self.assertEqual(candidates[i]["invoice_id"],originals[i]["invoice_id"].strip(" \t"))
                for col in f.FIELDNAMES[1:]:
                    self.assertEqual(candidates[i][col],originals[i][col])
    def test_35_no_casefold_automatic_change(self):
        candidate_rows=f.input_guard(self.candidate)
        self.assertEqual(candidate_rows[4]["invoice_id"],"fict-004")
    def test_36_rule_explicit(self):
        self.assertIn("TRIM_ONLY_ASCII_SP_TAB_EDGES",
                      {r["rule"] for r in self.audit})
    def test_37_approval_is_synthetic_only(self):
        self.assertTrue(self.summary["synthetic_rule_approval_only"])
        self.assertFalse(self.summary["buyer_approved_rule"])
    def test_38_original_sha_fixed(self):
        self.assertEqual(f.sha(self.original),self.summary["original_sha256"])
    def test_39_candidate_sha_fixed(self):
        self.assertEqual(f.sha(self.candidate),self.summary["candidate_sha256"])
    def test_40_before_baseline_one_issue(self):
        self.assertEqual(self.summary["baseline_issues"],1)
    def test_41_after_guard_four_issues(self):
        self.assertEqual(self.summary["improved_issues"],4)
    def test_42_after_candidate_four_issues(self):
        self.assertEqual(self.summary["candidate_issues"],4)
    def test_43_three_casefold_reviews(self):
        self.assertEqual(self.summary["casefold_review_added"],3)
    def test_44_issue_diff_preserves_old(self):
        b=set(codes(f.baseline,self.original))
        a=set(codes(f.improved,self.original))
        self.assertTrue(b.issubset(a))
        self.assertEqual(len(a-b),3)
    def test_45_no_private_invoice_values_in_issue_reports(self):
        for name in ("s09_baseline_issues.csv","s09_guarded_issues.csv","s09_candidate_issues.csv"):
            self.assertNotIn(b"FICT-",self.files[name])
    def test_46_row_sha_original(self):
        for idx,a in enumerate(self.audit):
            self.assertEqual(a["original_row_sha256"],f.sha(f.canonical(self.rows[idx])))
    def test_47_row_sha_candidate(self):
        parsed=f.input_guard(self.candidate)
        for idx,a in enumerate(self.audit):
            self.assertEqual(a["candidate_row_sha256"],f.sha(f.canonical(parsed[idx])))
    def test_48_hashes_are_64_lowercase_hex(self):
        for a in self.audit:
            self.assertEqual(len(a["invoice_id_before_sha256"]),64)
            self.assertRegex(a["invoice_id_before_sha256"],r"^[a-f0-9]{64}$")
    def test_49_manifest_contains_all_outputs(self):
        self.assertEqual(set(self.manifest["files"]),set(f.DELIVERY_NAMES))
    def test_50_manifest_all_hashes(self):
        for name,info in self.manifest["files"].items():
            b=(f.HERE/name).read_bytes()
            self.assertEqual(info["sha256"],f.sha(b))
            self.assertEqual(info["bytes"],len(b))
    def test_51_verification_idempotent(self):
        self.assertEqual(f.calculate(),f.calculate())
    def test_52_no_overwrite_build(self):
        with self.assertRaisesRegex(f.Hold,"ALREADY_EXISTS"):
            f.build()
    def test_53_reject_nonfictional_id(self):
        raw=self.original.replace(b"FICT-001",b"CLIENT-001",1)
        with self.assertRaisesRegex(f.Hold,"NONFICTIONAL"):
            f.input_guard(raw)
    def test_54_reject_formula_input(self):
        raw=self.original.replace(b"FICT-001",b"=1+1",1)
        with self.assertRaises(f.Hold):
            f.input_guard(raw)
    def test_55_reject_lf_multiline_input(self):
        raw=self.original.replace(b"FICT-001",b'"FICT-\n001"',1)
        with self.assertRaisesRegex(f.Hold,"MULTILINE"):
            f.input_guard(raw)
    def test_56_reject_crlf_input(self):
        with self.assertRaisesRegex(f.Hold,"MULTILINE"):
            f.input_guard(self.original.replace(b"\n",b"\r\n"))
    def test_57_reject_missing_row(self):
        raw=b"\n".join(self.original.splitlines()[:-1])+b"\n"
        with self.assertRaises(f.Hold):f.input_guard(raw)
    def test_58_reject_extra_row(self):
        raw=self.original+self.original.splitlines()[1]+b"\n"
        with self.assertRaises(f.Hold):f.input_guard(raw)
    def test_59_reject_header_change(self):
        raw=self.original.replace(b"invoice_id,invoice_date",b"client_id,invoice_date",1)
        with self.assertRaisesRegex(f.Hold,"HEADER"):f.input_guard(raw)
    def test_60_reject_nul(self):
        with self.assertRaisesRegex(f.Hold,"BINARY"):f.input_guard(self.original+b"\0")
    def test_61_reject_invalid_utf8(self):
        with self.assertRaisesRegex(f.Hold,"UTF8"):f.input_guard(self.original+b"\xff")
    def test_62_reject_large_csv(self):
        with self.assertRaisesRegex(f.Hold,"BINARY_OR_SIZE"):f.input_guard(self.original+b" "*1048576)
    def test_63_all_25_ids_fictional(self):
        self.assertTrue(all(x["invoice_id"].strip().lower().startswith("fict-") for x in self.rows))
    def test_64_no_client_data_or_contacts(self):
        self.assertTrue(self.summary["no_client_or_customer_data"])
        self.assertFalse(self.summary["buyer_contacted"])
        self.assertFalse(self.summary["order_funded"])
    def test_65_no_paid_api_unknown_replay(self):
        self.assertEqual(self.summary["paid_api_calls"],0)
        self.assertFalse(self.summary["unknown_replay"])
    def test_66_no_claim_casefold_equals_true_duplicate(self):
        self.assertTrue(self.summary["casefold_is_review_not_true_duplicate"])
    def test_67_quote_matches_published_offers(self):
        self.assertIn("USD29",self.summary["offer"])
        self.assertIn("from USD49",self.summary["offer"])
    def test_68_new_core_schema_does_not_change_old_scope(self):
        self.assertEqual(f.baseline.VERSION,f.improved.VERSION)
        self.assertEqual(f.baseline.REQUIRED,f.improved.REQUIRED)
    def test_69_no_mutation_to_published_source(self):
        self.assertEqual(f.sha((f.HERE/"baseline_invoice_reconcile.py").read_bytes()),
                         f.PUBLISHED_SHA)
    def test_70_25_row_file_hash_differs_after_approved_trim(self):
        self.assertNotEqual(self.summary["original_sha256"],self.summary["candidate_sha256"])

if __name__=="__main__":
    unittest.main()
