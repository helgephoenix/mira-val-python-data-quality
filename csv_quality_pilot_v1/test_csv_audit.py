"""Windows real isolated QA acceptance for Mira Val client-ready CSV pilot."""
import tempfile,unittest,sys,json,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from csv_audit import inspect,html_page,cli
class Tests(unittest.TestCase):
 def setUp(self):
  self.t=tempfile.TemporaryDirectory()
  self.addCleanup(self.t.cleanup)
  self.p=Path(self.t.name)
  self.csv=self.p/"input.csv"
  self.schema=self.p/"schema.json"
  self.spec={"required":["id","amount","status"],"unique":["id"],"numeric":["amount"],"allowed":{"status":["paid","pending"]}}
  self.schema.write_text(json.dumps(self.spec),encoding="utf-8")
 def write(self,text):self.csv.write_text(text,"utf8")
 def test_clean_csv(self):
  self.write("id,amount,status\n1,2.50,paid\n2,4.0,pending\n")
  r=inspect(self.csv,self.schema);self.assertEqual((r["status"],r["problems"]),( "PASS",0))
 def test_exact_issue_codes(self):
  self.write("id,amount,status\n1,2.50,paid\n1,hello,invalid\n,4,pending\n")
  r=inspect(self.csv,self.schema)
  self.assertEqual(r["issueCounts"],{"duplicate_unique":1,"invalid_numeric":1,"value_not_allowed":1,"missing_required":1})
 def test_semicolon(self):
  self.write("id;amount;status\n1;2.50;paid\n2;4;pending\n")
  self.assertEqual(inspect(self.csv,self.schema)["recordsChecked"],2)
 def test_tsv(self):
  self.write("id\tamount\tstatus\n1\t2.50\tpaid\n")
  self.assertEqual(inspect(self.csv,self.schema)["status"],"PASS")
 def test_duplicate_heading(self):
  self.write("id,id,status\n1,2,paid\n")
  with self.assertRaises(ValueError):inspect(self.csv,self.schema)
 def test_missing_heading(self):
  self.write("id,status\n1,paid\n")
  with self.assertRaises(ValueError):inspect(self.csv,self.schema)
 def test_column_mismatch(self):
  self.write("id,amount,status\n1,2,paid,extra\n")
  self.assertEqual(inspect(self.csv,self.schema)["issueCounts"]["wrong_column_count"],1)
 def test_nonfinite_decimal(self):
  self.write("id,amount,status\n1,NaN,paid\n2,Infinity,pending\n")
  self.assertEqual(inspect(self.csv,self.schema)["issueCounts"]["invalid_numeric"],2)
 def test_private_values_not_in_results(self):
  self.write("id,amount,status\ncustomer-secret-123,not-number,bad\n")
  r=inspect(self.csv,self.schema)
  self.assertNotIn("customer-secret-123",json.dumps(r)+html_page(r))
 def test_html_escaped_schema_heading(self):
  self.spec["required"]=["id","amount","status","<script>alert(1)</script>"]
  self.schema.write_text(json.dumps(self.spec),"utf8")
  self.write("id,amount,status,<script>alert(1)</script>\n1,2,paid,\n")
  page=html_page(inspect(self.csv,self.schema))
  self.assertNotIn("<script>",page)
  self.assertIn("&lt;script&gt;",page)
 def test_binary_nul(self):
  self.csv.write_bytes(b"id,amount,status\x00\n")
  with self.assertRaises(ValueError):inspect(self.csv,self.schema)
 def test_invalid_utf8(self):
  self.csv.write_bytes(b"id,amount,status\n1,\xff,paid")
  with self.assertRaises(ValueError):inspect(self.csv,self.schema)
 def test_oversize_gate(self):
  self.write("id,amount,status\n1,2,paid")
  with self.assertRaises(ValueError):inspect(self.csv,self.schema,limit=3)
 def test_symlink_gate(self):
  self.write("id,amount,status\n1,2,paid")
  link=self.p/"link.csv"
  try:link.symlink_to(self.csv)
  except OSError:self.skipTest("Windows developer symlinks restricted")
  with self.assertRaises(ValueError):inspect(link,self.schema)
 def test_cli_writes_and_returns_data_errors(self):
  self.write("id,amount,status\n1,no,paid\n")
  c=cli(["--input",str(self.csv),"--schema",str(self.schema),"--out",str(self.p/"out")])
  self.assertEqual(c,2);self.assertTrue((self.p/"out"/"report.html").is_file())
 def test_cli_clean(self):
  self.write("id,amount,status\n1,2,paid\n")
  self.assertEqual(cli(["--input",str(self.csv),"--schema",str(self.schema),"--out",str(self.p/"out")]),0)
 def test_invalid_schema(self):
  self.write("id,amount,status\n1,2,paid\n")
  self.schema.write_text('{"required":[]}',"utf8")
  with self.assertRaises(ValueError):inspect(self.csv,self.schema)
if __name__=="__main__":unittest.main(verbosity=2)
