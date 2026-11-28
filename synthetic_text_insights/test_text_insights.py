import unittest,csv,tempfile,json
from pathlib import Path
from text_insights import tokens,analyze,run
class PilotTests(unittest.TestCase):
 def test_positive(self):self.assertEqual(analyze("Great helpful fast service")["sentiment_demo"],"positive")
 def test_negative(self):self.assertEqual(analyze("Broken slow service and failed request")["sentiment_demo"],"negative")
 def test_neutral(self):self.assertEqual(analyze("Project meeting notes")["sentiment_demo"],"neutral")
 def test_case(self):self.assertEqual(tokens("HELLO, Hello"),["hello","hello"])
 def test_stopwords(self):self.assertNotIn("the",analyze("the issue")["keywords"])
 def test_nonlatin(self):self.assertIn("привет",tokens("Привет мир"))
 def test_invalid(self):
  with self.assertRaises(ValueError):tokens(None)
 def test_row_pilot(self):
  with tempfile.TemporaryDirectory() as t:
   a=Path(t)/"src.csv";b=Path(t)/"out.json"
   with a.open("w",encoding="utf8",newline="") as f:
    w=csv.writer(f);w.writerow(["id","text"]);w.writerow([1,"Great support"]);w.writerow([2,"Broken response"])
   self.assertEqual(run(a,b),2)
   data=json.loads(b.read_text(encoding="utf8"))
   self.assertEqual([x["sentiment_demo"] for x in data["records"]],["positive","negative"])
 def test_no_source_overwrite(self):
  with tempfile.TemporaryDirectory() as t:
   a=Path(t)/"src.csv";a.write_text("text\\ngood\\n",encoding="utf8")
   with self.assertRaises(ValueError):run(a,a)
   self.assertTrue(a.exists())
 def test_no_text_header(self):
  with tempfile.TemporaryDirectory() as t:
   a=Path(t)/"src.csv";a.write_text("body\\ngood\\n",encoding="utf8")
   with self.assertRaises(ValueError):run(a,Path(t)/"out.json")
if __name__=="__main__":unittest.main(verbosity=2)
