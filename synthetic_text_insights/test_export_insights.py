import unittest,tempfile,json,csv
from pathlib import Path
from export_insights import export
class ExportTests(unittest.TestCase):
 def fixture(self,folder):
  src=Path(folder)/"a.json"
  src.write_text(json.dumps({"records":[{"row":1,"sentiment_demo":"positive","positive_cues":1,"negative_cues":0,"token_count":2,"keywords":["great","service"]}]}),encoding="utf8")
  return src
 def test_csv_and_summary(self):
  with tempfile.TemporaryDirectory() as t:
   source=self.fixture(t);o=Path(t)/"out.csv";s=Path(t)/"summary.json"
   result=export(source,o,s)
   with o.open(encoding="utf-8-sig",newline="") as f:row=list(csv.DictReader(f))[0]
   self.assertEqual(row["keywords"],"great | service")
   self.assertEqual(result["sentiment_demo_counts"],{"positive":1})
   self.assertEqual(json.loads(s.read_text())["count"],1)
 def test_same_source_and_csv_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   a=self.fixture(t)
   with self.assertRaises(ValueError): export(a,a,Path(t)/"other.json")
 def test_same_outputs_rejected(self):
  with tempfile.TemporaryDirectory() as t:
   a=self.fixture(t);b=Path(t)/"out.json"
   with self.assertRaises(ValueError):export(a,b,b)
 def test_malformed_json_structure(self):
  with tempfile.TemporaryDirectory() as t:
   a=Path(t)/"source.json";a.write_text('{"records":{}}',encoding="utf8")
   with self.assertRaises(ValueError):export(a,Path(t)/"out.csv",Path(t)/"summary.json")
 def test_no_rows(self):
  with tempfile.TemporaryDirectory() as t:
   a=Path(t)/"source.json";a.write_text('{"records":[]}',encoding="utf8")
   result=export(a,Path(t)/"out.csv",Path(t)/"summary.json")
   self.assertEqual(result["count"],0)
if __name__=="__main__": unittest.main(verbosity=2)
