"""No-network functional tests for the Mira Val CSV deduplication pilot."""
import csv
from pathlib import Path
import tempfile
import unittest
from csv_dedupe import dedupe, read_csv, run, sha256_file

class CsvDedupeTests(unittest.TestCase):
    def setUp(self):
        self.cols=["sku","title","price","color","notes"]
        self.a={"sku":"A","title":"Pen","price":"2","color":"blue","notes":""}
        self.b={"sku":"B","title":"Cup","price":"5","color":"red","notes":"red ceramic"}
    def test_exact_removes_identical(self):
        out,meta=dedupe([self.a,self.a.copy(),self.b],self.cols)
        self.assertEqual((out,meta["removed_rows"]),([self.a,self.b],1))
    def test_keeps_distinct_variants(self):
        variant={**self.a,"color":"red"}
        out,meta=dedupe([self.a,variant],self.cols)
        self.assertEqual((out,meta["removed_rows"]),([self.a,variant],0))
    def test_keeps_distinct_whitespace(self):
        out,_=dedupe([self.a,{**self.a,"title":"Pen "}],self.cols)
        self.assertEqual(len(out),2)
    def test_keeps_distinct_case_default(self):
        out,_=dedupe([self.a,{**self.a,"title":"pen"}],self.cols)
        self.assertEqual(len(out),2)
    def test_casefold_merge_when_enabled(self):
        out,meta=dedupe([self.a,{**self.a,"title":"pen"}],self.cols,case_insensitive=True)
        self.assertEqual(len(out),1)
        self.assertEqual(out[0]["title"],"Pen")
    def test_same_field_order_preserved(self):
        out,_=dedupe([self.b,self.a,self.b],self.cols)
        self.assertEqual([r["sku"] for r in out],["B","A"])
    def test_zero_rows(self):
        out,report=dedupe([],self.cols)
        self.assertEqual((len(out),report["removed_rows"]),(0,0))
    def test_single_record(self):
        out,report=dedupe([self.a],self.cols)
        self.assertEqual((out,report["output_rows"]),([self.a],1))
    def test_keyed_mode_best_completeness(self):
        richer={**self.a,"notes":"new","color":"blue"}
        out,r=dedupe([self.a,richer],self.cols,key_fields=["sku","title","price"])
        self.assertEqual(out[0],richer)
        self.assertEqual((r["removed_rows"],r["more_complete_replacements"]),(1,1))
    def test_keyed_conflicting_tie_holds_instead_of_silent_deletion(self):
        alt={**self.a,"color":"green"}
        with self.assertRaisesRegex(ValueError,"HOLD_AMBIGUOUS_KEY_COLLISION"):
            dedupe([self.a,alt],self.cols,key_fields=["sku"])
    def test_empty_key_row_never_deleted(self):
        no_sku={**self.a,"sku":""}
        out,r=dedupe([no_sku,no_sku],self.cols,key_fields=["sku"])
        self.assertEqual(len(out),2)
        self.assertEqual(r["removed_rows"],0)
    def test_missing_key_rejected(self):
        with self.assertRaisesRegex(ValueError,"Missing key"):
            dedupe([self.a],self.cols,key_fields=["not_in_csv"])
    def test_duplicate_key_rejected(self):
        with self.assertRaisesRegex(ValueError,"Duplicate key"):
            dedupe([self.a],self.cols,key_fields=["sku","sku"])
    def test_utf8_bom_parses(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"in.csv";p.write_text("\ufeffsku,title\n1,Pen\n",encoding="utf8")
            cols,rs=read_csv(p)
            self.assertEqual((cols,rs),(["sku","title"],[{"sku":"1","title":"Pen"}]))
    def test_duplicate_header_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"in.csv";p.write_text("sku,sku\na,b\n",encoding="utf8")
            with self.assertRaises(ValueError):read_csv(p)
    def test_malformed_rows_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"in.csv";p.write_text("sku,title\nA,Pen,Extra\n",encoding="utf8")
            with self.assertRaises(ValueError):read_csv(p)
    def test_refuses_existing_report_before_writing_csv(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"in.csv";p.write_text("a\\n1\\n",encoding="utf8")
            q=Path(d)/"out.csv";r=q.with_suffix(".csv.report.json")
            r.write_text("preserve this report",encoding="utf8")
            with self.assertRaisesRegex(ValueError,"Report exists"):run([str(p),str(q)])
            self.assertFalse(q.exists())
            self.assertEqual(r.read_text("utf8"),"preserve this report")
    def test_refuses_input_same_output(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"in.csv";p.write_text("a\n1\n",encoding="utf8")
            with self.assertRaisesRegex(ValueError,"source input"):run([str(p),str(p)])
    def test_refuses_existing_output(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"in.csv";p.write_text("a\n1\n",encoding="utf8")
            q=Path(d)/"out.csv";q.write_text("existing",encoding="utf8")
            with self.assertRaisesRegex(ValueError,"Output exists"):run([str(p),str(q)])
            self.assertEqual(q.read_text("utf8"),"existing")
    def test_writes_original_column_order_and_report(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"synthetic.csv"
            with p.open("w",encoding="utf8",newline="") as f:
                w=csv.DictWriter(f,fieldnames=self.cols);w.writeheader();w.writerows([self.b,self.a,self.b])
            q=Path(d)/"clean.csv";report=run([str(p),str(q)])
            self.assertEqual((report["input_rows"],report["output_rows"]),(3,2))
            self.assertEqual(report["status"],"PASS_LOCAL_SYNTHETIC_DEMO")
            self.assertEqual(sha256_file(p),report["input_sha256"])
            self.assertTrue(q.with_suffix(".csv.report.json").is_file())
            cols,rs=read_csv(q);self.assertEqual(cols,self.cols)
            self.assertEqual(rs,[self.b,self.a])
    def test_keyed_blank_protects(self):
        out,r=dedupe([{**self.a,"sku":" "},{**self.a,"sku":" "}],self.cols,key_fields=["sku"])
        self.assertEqual((len(out),r["removed_rows"]),(2,0))
    def test_quoted_csv_unicode(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"synthetic.csv";p.write_text("sku,title,notes\nA,\"Sáme, Größe\",\"line 1\nline 2\"\nA,\"Sáme, Größe\",\"line 1\nline 2\"\n",encoding="utf8")
            q=Path(d)/"out.csv";r=run([str(p),str(q)])
            self.assertEqual((r["output_rows"],r["removed_rows"]),(1,1))
            self.assertEqual(read_csv(q)[1][0]["title"],"Sáme, Größe")
    def test_bad_encoding_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"in.csv";p.write_bytes(b"sku,title\nA,\xff\n")
            with self.assertRaises(UnicodeError):read_csv(p)
    def test_negative_zero_info(self):
        o,r=dedupe([self.a,self.a],self.cols)
        self.assertFalse(r["case_insensitive"])
        self.assertEqual(r["mode"],"exact_full_row")


    def test_keyed_conflicting_price_holds(self):
        conflicting={**self.a,"price":"3.00"}
        with self.assertRaisesRegex(ValueError,"HOLD_AMBIGUOUS_KEY_COLLISION"):
            dedupe([self.a,conflicting],self.cols,key_fields=["sku"])

    def test_keyed_conflicting_title_holds(self):
        conflicting={**self.a,"title":"Different invented product"}
        with self.assertRaisesRegex(ValueError,"HOLD_AMBIGUOUS_KEY_COLLISION"):
            dedupe([self.a,conflicting],self.cols,key_fields=["sku"])

    def test_keyed_complementary_incomplete_records_hold(self):
        left={**self.a,"color":"","notes":"one"}
        right={**self.a,"color":"blue","notes":""}
        with self.assertRaisesRegex(ValueError,"HOLD_AMBIGUOUS_KEY_COLLISION"):
            dedupe([left,right],self.cols,key_fields=["sku"])

    def test_keyed_identical_records_still_merge(self):
        out,r=dedupe([self.a,self.a.copy()],self.cols,key_fields=["sku"])
        self.assertEqual((out,r["removed_rows"]),([self.a],1))

    def test_keyed_strict_superset_still_replaces(self):
        partial={**self.a,"notes":"","color":""}
        complete={**self.a,"notes":"synthetic note"}
        out,r=dedupe([partial,complete],self.cols,key_fields=["sku"])
        self.assertEqual(out,[complete])
        self.assertEqual(r["more_complete_replacements"],1)

    def test_keyed_reverse_strict_superset_keeps_first(self):
        partial={**self.a,"notes":"","color":""}
        complete={**self.a,"notes":"synthetic note"}
        out,r=dedupe([complete,partial],self.cols,key_fields=["sku"])
        self.assertEqual(out,[complete])
        self.assertEqual(r["more_complete_replacements"],0)

    def test_keyed_hold_does_not_expose_values_in_error(self):
        conflicting={**self.a,"price":"SECRET_FICTIONAL_PRICE_23"}
        try:
            dedupe([self.a,conflicting],self.cols,key_fields=["sku"])
        except ValueError as exc:
            self.assertIn("HOLD_AMBIGUOUS_KEY_COLLISION",str(exc))
            self.assertNotIn("SECRET_FICTIONAL_PRICE_23",str(exc))
        else:
            self.fail("Ambiguity must fail closed")

    def test_keyed_conflict_cli_preserves_input_and_outputs_absent(self):
        with tempfile.TemporaryDirectory() as d:
            src=Path(d)/"synthetic-conflict.csv"
            dst=Path(d)/"candidate.csv"
            src.write_text("sku,title,price,color,notes\nSYN-001,Pen,12.50,blue,\nSYN-001,Pen,13.00,blue,\n",encoding="utf-8")
            prior=sha256_file(src)
            with self.assertRaisesRegex(ValueError,"HOLD_AMBIGUOUS_KEY_COLLISION"):
                run([str(src),str(dst),"--key-fields","sku"])
            self.assertEqual(sha256_file(src),prior)
            self.assertFalse(dst.exists())
            self.assertFalse(dst.with_suffix(".csv.report.json").exists())

if __name__=="__main__":unittest.main(verbosity=1)
