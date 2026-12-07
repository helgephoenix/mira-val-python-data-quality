import csv, io, json, tempfile, unittest
from pathlib import Path
import invoice_reconcile as q
HEAD="invoice_id,invoice_date,currency,subtotal,tax,total\n"
GOOD=HEAD+"FICT-001,2026-12-01,EUR,10.00,1.90,11.90\n"
def run(s):return q.analyze(s.encode("utf-8"))
class InvoiceReconcileTests(unittest.TestCase):
 def test_clean(self):self.assertEqual(run(GOOD),(1,[]))
 def test_exact_decimal_cents(self):self.assertEqual(run(HEAD+"F-1,2026-12-01,EUR,0.10,0.20,0.30\n"),(1,[]))
 def test_mismatch(self):self.assertIn((2,"subtotal_tax_total_mismatch"),run(HEAD+"F-1,2026-12-01,EUR,1.00,0.10,1.20\n")[1])
 def test_duplicate(self):self.assertIn((3,"duplicate_invoice_id"),run(GOOD+"FICT-001,2026-12-02,EUR,2.00,1.00,3.00\n")[1])
 def test_missing_invoice(self):self.assertIn((2,"missing_invoice_id"),run(HEAD+",2026-12-01,EUR,1,1,2\n")[1])
 def test_invalid_leap(self):self.assertIn((2,"invalid_invoice_date"),run(HEAD+"F-1,2026-02-29,EUR,1,1,2\n")[1])
 def test_good_leap(self):self.assertEqual(run(HEAD+"F-1,2024-02-29,EUR,1,1,2\n")[1],[])
 def test_invalid_currency(self):self.assertIn((2,"invalid_currency_code"),run(HEAD+"F-1,2026-12-01,eu,1,1,2\n")[1])
 def test_invalid_subtotal(self):self.assertIn((2,"invalid_subtotal"),run(HEAD+"F-1,2026-12-01,EUR,abc,1,2\n")[1])
 def test_negative_amount(self):self.assertIn((2,"invalid_total"),run(HEAD+"F-1,2026-12-01,EUR,1,1,-2\n")[1])
 def test_three_decimals(self):self.assertIn((2,"invalid_tax"),run(HEAD+"F-1,2026-12-01,EUR,1,0.001,1\n")[1])
 def test_nan_rejected(self):self.assertIn((2,"invalid_total"),run(HEAD+"F-1,2026-12-01,EUR,1,0,NaN\n")[1])
 def test_no_external_file_data_in_summary(self):
  raw=(HEAD+"my-real-secret-token,2026-12-01,EUR,1,0,3\n").encode()
  issues,summary=q.report(raw)
  self.assertNotIn(b"my-real-secret-token",issues)
  self.assertNotIn("my-real-secret-token",json.dumps(summary))
 def test_excel_formula_never_echoed(self):
  raw=(HEAD+"=1+1,2026-12-01,EUR,1,0,2\\n").encode()
  issues,summary=q.report(raw)
  self.assertNotIn(b"=1+1",issues)
 def test_too_many_rows_holds(self):
  many=(HEAD+"F-1,2026-12-01,EUR,1,0,1\n"*501).encode()
  with self.assertRaisesRegex(q.ScopeError,"too_many_rows"):q.analyze(many)
 def test_duplicate_headers_holds(self):
  with self.assertRaises(q.ScopeError):q.analyze((HEAD.replace("tax,total","tax,tax")+"F-1,2026-12-01,EUR,1,0,1\n").encode())
 def test_missing_required_column_holds(self):
  with self.assertRaises(q.ScopeError):q.analyze(b"id,amount\nA,2\n")
 def test_extra_columns_holds(self):
  with self.assertRaises(q.ScopeError):q.analyze((GOOD.rstrip("\n")+",junk\n").encode())
 def test_non_utf8_holds(self):
  with self.assertRaises(q.ScopeError):q.analyze(b"\xff\xfe\xff")
 def test_utf8_bom_supported(self):self.assertEqual(q.analyze(b"\xef\xbb\xbf"+GOOD.encode())[0],1)
 def test_size_cap_holds(self):
  with self.assertRaises(q.ScopeError):q.analyze(GOOD.encode()+b" "*1100000)
 def test_original_file_unchanged(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/"test.csv";out=Path(td)/"reports"
   p.write_text(GOOD,encoding="utf-8")
   h=q.hash_bytes(p.read_bytes())
   s=q.execute(p,out)
   self.assertEqual(s["issues_count"],0)
   self.assertEqual(h,q.hash_bytes(p.read_bytes()))
   self.assertTrue((out/"summary.json").exists())
 def test_reconciliation_idempotent(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/"test.csv";out=Path(td)/"reports"
   p.write_text(GOOD,encoding="utf-8")
   a=q.execute(p,out);b=q.execute(p,out)
   self.assertEqual(a["issues_csv_sha256"],b["issues_csv_sha256"])
 def test_collision_prevented(self):
  with tempfile.TemporaryDirectory() as td:
   out=Path(td)
   p=out/"issues.csv";p.write_text(GOOD)
   with self.assertRaises(q.ScopeError):q.execute(p,out)
 def test_cli_limit_validation(self):
  with tempfile.TemporaryDirectory() as td:
   p=Path(td)/"test.csv";p.write_text(GOOD)
   self.assertEqual(q.main([str(p),"--out",str(Path(td)/"out"),"--max-rows","900"]),2)
 def test_output_does_not_claim_customer(self):
  _,s=q.report(GOOD.encode())
  self.assertFalse(s["client_contract_verified"])
  self.assertFalse(s["client_data_used"])
if __name__=="__main__":unittest.main()
