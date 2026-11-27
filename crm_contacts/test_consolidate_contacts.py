import csv, tempfile, unittest
from pathlib import Path
from consolidate_contacts import normalize_header, normalize_contact, consolidate

class TestConsolidator(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
    def tearDown(self):
        self.tmp.cleanup()
    def csv(self, name, rows, headers=("Name","Email","Phone","Company")):
        p = self.root/name
        with p.open("w", encoding="utf-8", newline="") as f:
            wr = csv.writer(f); wr.writerow(headers); wr.writerows(rows)
        return p
    def rows(self, name):
        with (self.root/"out"/name).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    def runmerge(self, *paths):
        return consolidate(list(paths), self.root/"out")
    def test_header_alias(self):
        self.assertEqual(normalize_header("Contact_Name"), "name")
        self.assertEqual(normalize_header("E-Mail"), "email")
    def test_email_normalized(self):
        self.assertEqual(normalize_contact({"Email Address":" A@EXAMPLE.Com "},"x")["email"],"a@example.com")
    def test_phone_symbols_normalized(self):
        self.assertEqual(normalize_contact({"Phone":"+1 (555) 123-4567"},"x")["phone"],"+15551234567")
    def test_exact_email_merge_complementary(self):
        a=self.csv("a.csv",[["Alice","alice@example.com","","+Acme"]])
        b=self.csv("b.csv",[["Alice","ALICE@EXAMPLE.COM","+44 123456789",""]])
        result=self.runmerge(a,b)
        self.assertEqual(result["master_rows"],1)
        self.assertEqual(self.rows("contacts_master.csv")[0]["phone"],"+44123456789")
        self.assertEqual(self.rows("contacts_master.csv")[0]["source"],"a.csv;b.csv")
    def test_conflicting_company_flagged(self):
        a=self.csv("a.csv",[["Alice","alice@example.com","","Acme"]])
        b=self.csv("b.csv",[["Alice","alice@example.com","","Beta"]])
        result=self.runmerge(a,b)
        self.assertEqual(result["master_rows"],1)
        self.assertEqual(result["review_rows"],1)
        self.assertIn("conflicting_company",self.rows("review_required.csv")[0]["reason"])
    def test_invalid_email_held(self):
        a=self.csv("a.csv",[["Bad","not-an-email","","Acme"]])
        self.runmerge(a)
        self.assertEqual(len(self.rows("contacts_master.csv")),0)
        self.assertEqual(self.rows("review_required.csv")[0]["reason"],"invalid_email")
    def test_missing_contact_key_review(self):
        a=self.csv("a.csv",[["Missing","","","Acme"]]);self.runmerge(a)
        self.assertIn("no_contact_key",self.rows("review_required.csv")[0]["reason"])
    def test_shared_phone_is_flagged(self):
        a=self.csv("a.csv",[["Alice","alice@example.com","+1 555 333 2222","Acme"],["Bob","bob@example.com","+1 555 333 2222","Bco"]])
        self.runmerge(a)
        self.assertTrue(any("shared_phone" in x["reason"] for x in self.rows("review_required.csv")))
    def test_preserves_source_bytes(self):
        a=self.csv("a.csv",[["Alice","alice@example.com","",""]])
        before=a.read_bytes();self.runmerge(a)
        self.assertEqual(a.read_bytes(),before)
    def test_audit_and_log_counts(self):
        a=self.csv("a.csv",[["A","a@example.com","",""],["B","b@example.com","",""]])
        b=self.csv("b.csv",[["B","B@EXAMPLE.COM","",""]])
        result=self.runmerge(a,b)
        self.assertEqual(result["source_rows"],3)
        self.assertEqual(result["master_rows"],2)
        self.assertEqual([int(x["source_rows"]) for x in self.rows("import_log.csv")],[2,1])
    def test_missing_headers_fail_closed(self):
        a=self.csv("a.csv",[["Alice","Acme"]],headers=("Name","Company"))
        with self.assertRaisesRegex(ValueError,"No email/phone"):
            self.runmerge(a)
    def test_distinct_contacts_without_email_kept(self):
        a=self.csv("a.csv",[["Alice","","+49 111111111",""],["Bob","","+49 222222222",""]])
        self.assertEqual(self.runmerge(a)["master_rows"],2)
    def test_unique_phone_only_not_falsely_flagged(self):
        a=self.csv("a.csv",[["Drew","","+44 20 9999 8888","Delta"]])
        result=self.runmerge(a)
        self.assertEqual(result["master_rows"],1)
        self.assertEqual(result["review_rows"],0)

if __name__=="__main__":
    unittest.main()
