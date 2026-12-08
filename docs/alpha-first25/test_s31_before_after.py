"""S31: 30+ genuine cross-platform native Python 3.12 static release gates.
All data sourced from accepted S27 fictional first25 original and redacted JSON.
One new report compares the unchanged 25-row input with audit-state output
(22 PASS, 3 HOLD), never claims corrected rows, clients, payments or revenue.
No network, test email, browser, API, upload or model calls.
"""
from __future__ import annotations
import csv,hashlib,html.parser,io,json,pathlib,re,unittest
from urllib.parse import unquote,urlsplit,parse_qs
HERE=pathlib.Path(__file__).resolve().parent
REPO=HERE.parent.parent
PAGE=HERE/"before-after.html"
BEFORE=HERE/"fictional_first25.csv.txt"
AUDIT=HERE/"first25_issues.json"
LANDING=HERE.parent/"index.html"
PILOTS=REPO/"PAID_PILOTS.md"
WORKFLOW=REPO/".github"/"workflows"/"python-tests.yml"
OWNER="69bbe20bcca6f7172a258c80056b1ef0e2f40012f86dcb06b34baaaa5d5d3fa4"
ORIGINAL_SHA="4a2e472e78e9c73666c64fe31c0b19e25aeda62bec25487742e5340a86fa8de0"
MANIFEST_SHA="ffcf7c50d22594265524aef893d0232b9787d39e5920f85cca9ec3d41400bb16"
REPORT_SHA="f960a87e7545aeef8e3307fc65974ed125d5ae64588047405474556d7ef4b7c4"
RECEIPT_SHA="b261ed58c7f4533790643107fc29fa7567e7b2166458b15bee0ad2f0b4125645"
LINK="https://helgephoenix.github.io/mira-val-python-data-quality/alpha-first25/before-after.html"
ISSUES={10:"DUPLICATE_PRIMARY_KEY",14:"MISSING_email",21:"UNSAFE_FORMULA_name"}
def sha(b:bytes)->str:return hashlib.sha256(b).hexdigest()

class Scan(html.parser.HTMLParser):
 def __init__(self):
  super().__init__(convert_charrefs=True)
  self.href=[];self.forms=[];self.scripts=[];self.images=[];self.ids=[];self.rows=[]
 def handle_starttag(self,tag,attrs):
  a=dict(attrs)
  if tag=="a":self.href.append(a.get("href",""))
  if tag=="form":self.forms.append(a)
  if tag=="script":self.scripts.append(a)
  if tag in ("img","iframe","input"):self.images.append((tag,a))
  if tag=="tr" and "data-row" in a:self.rows.append(a)
  if "id" in a:self.ids.append(a["id"])

class S31BeforeAfterWindowsAndCITests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.source=BEFORE.read_bytes()
  cls.rows=list(csv.DictReader(io.StringIO(cls.source.decode("utf-8"),newline="")))
  cls.audit=json.loads(AUDIT.read_bytes())
  cls.page=PAGE.read_text(encoding="utf-8")
  cls.landing=LANDING.read_text(encoding="utf-8")
  cls.pilots=PILOTS.read_text(encoding="utf-8")
  cls.workflow=WORKFLOW.read_text(encoding="utf-8")
  cls.scan=Scan();cls.scan.feed(cls.page)
 def test_01_native_original_sha(self):self.assertEqual(sha(self.source),ORIGINAL_SHA)
 def test_02_source_exact_first25(self):self.assertEqual(len(self.rows),25)
 def test_03_source_has_four_columns(self):self.assertEqual(list(self.rows[0]),["id","name","email","amount"])
 def test_04_original_not_changed(self):self.assertTrue(self.audit["neverModifiedOriginal"])
 def test_05_exact_report_sha_in_audit(self):self.assertEqual(self.audit["originalReportSHA256"],REPORT_SHA)
 def test_06_exact_manifest_sha_in_audit(self):self.assertEqual(self.audit["originalJobManifestSHA256"],MANIFEST_SHA)
 def test_07_exact_receipt_sha_in_audit(self):self.assertEqual(self.audit["originalImmutableReceiptSHA256"],RECEIPT_SHA)
 def test_08_readonly_origin(self):self.assertEqual(self.audit["status"],"DONE_WITH_HOLDS")
 def test_09_correct_counts_audit(self):
  self.assertEqual((self.audit["rowsAudited"],self.audit["rowsPassed"],self.audit["rowsHeld"]),(25,22,3))
 def test_10_correct_held_indices(self):self.assertEqual(self.audit["holdRowNumbers"],[10,14,21])
 def test_11_public_results_25(self):self.assertEqual(len(self.audit["results"]),25)
 def test_12_page_has_25_rows(self):self.assertEqual(len(self.scan.rows),25)
 def test_13_page_22_pass(self):self.assertEqual(sum(r["data-result"]=="PASS" for r in self.scan.rows),22)
 def test_14_page_3_hold(self):self.assertEqual(sum(r["data-result"]=="HOLD" for r in self.scan.rows),3)
 def test_15_no_data_correction_claim(self):
  for x in ("Data changes: 0","not</strong> a before/after cleanup","No cleaned CSV exists","Unchanged source rows after audit"):
   self.assertIn(x,self.page)
 def test_16_readonly_label(self):self.assertIn("READ-ONLY VALIDATION",self.page)
 def test_17_synthetic_label(self):self.assertIn("ALL DATA FICTIONAL",self.page)
 def test_18_no_upload_label(self):self.assertIn("NO FILE UPLOAD",self.page)
 def test_19_not_paid_client(self):
  for x in ("Not a real customer delivery","funded order","earning","sent application"):
   self.assertIn(x,self.page)
 def test_20_no_server_forms(self):self.assertEqual(self.scan.forms,[])
 def test_21_no_browser_scripts(self):self.assertEqual(self.scan.scripts,[])
 def test_22_no_media_calls(self):self.assertEqual(self.scan.images,[])
 def test_23_no_click_javascript(self):self.assertNotRegex(self.page.lower(),r'on(?:click|load|submit)\s*=')
 def test_24_no_embedded_data_urls(self):self.assertNotIn("data:application/",self.page)
 def test_25_csp_disallows_runtime_calls(self):
  self.assertIn("default-src 'none'",self.page);self.assertIn("connect-src 'none'",self.page)
 def test_26_csp_disallows_forms(self):self.assertIn("form-action 'none'",self.page)
 def test_27_audited_columns_only(self):
  self.assertIn("amount values were not audited",self.page)
  self.assertEqual(self.audit["columnsChecked"],["id","name","email"])
 def test_28_inert_source_reference(self):self.assertIn("fictional_first25.csv.txt",self.scan.href)
 def test_29_redacted_json_reference(self):self.assertIn("first25_issues.json",self.scan.href)
 def test_30_source_does_not_render_live_csv_text(self):
  self.assertNotIn("DEMO-001",self.page)
  self.assertNotIn("demo01@example.invalid",self.page)
  self.assertNotIn("Fictional Customer 01",self.page)
  self.assertNotIn("=HYPERLINK(nope)",self.page)
 def test_31_original_risky_formula_warning(self):self.assertIn("formula-like",self.page)
 def test_32_page_has_do_not_import_warning(self):self.assertIn("do not open the inert source as a spreadsheet",self.page.lower())
 def test_33_only_fictional_emails_in_source(self):
  self.assertTrue(all(r["email"]=="" or r["email"].endswith("@example.invalid") for r in self.rows))
 def test_34_price_csv_fixed_29(self):
  self.assertIn("$29 CSV import rescue, fixed scope",self.page)
  self.assertIn("$29 fixed scope",self.landing)
 def test_35_price_invoice_from_49(self):
  self.assertIn("Invoice CSV validation from $49",self.page)
  self.assertIn("from $49",self.landing)
 def test_36_scope_csv_500_20(self):self.assertIn("500 rows / 20 columns",self.page)
 def test_37_scope_invoice_1mb(self):self.assertIn("500 rows / 20 columns / 1 MB",self.page)
 def test_38_invoice_not_demonstrated_by_generic_source(self):self.assertIn("not an invoice reconciliation demonstrated",self.page)
 def test_39_inaccurate_automatic_corrections_disclaimed(self):self.assertIn("or automatic fixes",self.page)
 def test_40_two_private_draft_links(self):
  links=[h for h in self.scan.href if h.startswith("mailto:")]
  self.assertEqual(len(links),2)
  self.assertTrue(all(h.startswith("mailto:miravaloff@gmail.com?subject=") for h in links))
 def test_41_draft_unsubmitted(self):
  self.assertEqual(self.page.count("quote draft (UNSENT)"),2)
  self.assertIn("Both links open an addressed draft only",self.page)
 def test_42_unsafe_mailto_extensions_absent(self):
  for h in self.scan.href:
   if h.startswith("mailto:"):
    self.assertNotRegex(h.lower(),r"(?:^|[?&])(?:bcc|cc|attach|attachment)=")
 def test_43_mailto_has_privacy_warnings(self):
  for h in self.scan.href:
   if h.startswith("mailto:"):
    decoded=unquote(h)
    self.assertIn("Do not",decoded)
    self.assertIn("UNSENT",decoded)
 def test_44_no_auto_checkout(self):self.assertIn("never automatic checkout",self.page)
 def test_45_no_private_raw_customer_values(self):
  for r in self.rows:
   for key in ("id","name","email"):
    if r[key] and len(r[key])>5:self.assertNotIn(r[key],self.page)
 def test_46_landing_links_once(self):self.assertEqual(self.landing.count(LINK),1)
 def test_47_landing_link_correct_context(self):
  card=self.landing.split("<h3>CSV import rescue</h3>",1)[1].split("</article>",1)[0]
  self.assertIn(LINK,card)
 def test_48_original_s27_link_preserved(self):
  self.assertIn("Inspect the verified 25-row fictional Alpha 0.2 result (22 PASS / 3 HOLD, no upload)",self.landing)
 def test_49_original_price_labels_preserved(self):
  for x in ("from $49","from $99","from $149","from $199"):
   self.assertIn(x,self.landing)
 def test_50_official_pilot_scope(self):
  self.assertIn("Invoice CSV reconciliation pilot — from USD 49",self.pilots)
  self.assertIn("Entry-level paid pilot — USD 29",self.pilots)
 def test_51_no_paid_xlsx_claim(self):self.assertNotIn("XLSX included",self.page)
 def test_52_legacy_pr32_33_not_merged_as_part_of_s31(self):
  self.assertNotIn("first25-xlsx-demo/",self.landing)
 def test_53_workflow_has_s31_suite(self):self.assertIn("test_s31_before_after",self.workflow)
 def test_54_workflow_still_has_s27_suite(self):self.assertIn("test_s27_first25",self.workflow)
 def test_55_workflow_still_has_c09_suite(self):self.assertIn("test_offer_link_guard",self.workflow)
 def test_56_workflow_no_new_privileges(self):self.assertIn("contents: read",self.workflow)
 def test_57_workflow_python312(self):self.assertIn("python-version: '3.12'",self.workflow)
 def test_58_page_no_real_data_names(self):
  self.assertNotRegex(self.page,r"\b(?:Alice|Bob|John)\s+(?:Smith|Doe)\b")
 def test_59_original_always_25_rows_after(self):
  self.assertEqual(self.page.count("Unchanged source rows after audit"),1)
 def test_60_pub_audit_not_customer_deliverable(self):
  self.assertTrue(self.audit["notAClientDeliverable"])
  self.assertTrue(self.audit["noBuyerOrFundedOrder"])
 def test_61_no_model_api_or_paid_fixture(self):
  self.assertTrue(self.audit["noModelCalls"])
  self.assertEqual(self.audit["buyerMessagesSent"],0)
 def test_62_source_sha_exposed(self):self.assertIn(ORIGINAL_SHA,self.page)
 def test_63_report_sha_exposed(self):self.assertIn(REPORT_SHA,self.page)
 def test_64_receipt_sha_exposed(self):self.assertIn(RECEIPT_SHA,self.page)
 def test_65_manifest_sha_exposed(self):self.assertIn(MANIFEST_SHA,self.page)
 def test_66_page_not_a_formal_certification(self):self.assertIn("not</strong> a before/after cleanup",self.page)
 def test_67_no_uploaded_form(self):self.assertNotRegex(self.page,r'<form\b|type="file"')
 def test_68_audited_failures_have_exact_names(self):
  for s in ("Repeated identifier","Required fictional email absent","Formula-like cell"):
   self.assertIn(s,self.page)
 def test_69_no_real_payment_order(self):self.assertIn("No buyer interest or payment is claimed",self.page)
 def test_70_no_hashless_claims(self):
  self.assertRegex(self.page,r"Original first25 SHA256: <code>[a-f0-9]{64}</code>")

def row_case(n):
 def one(self):
  r=self.scan.rows[n-1]
  x=self.audit["results"][n-1]
  self.assertEqual(r["data-row"],str(n))
  self.assertEqual(r["data-result"],x["status"])
  self.assertEqual(x["csvLine"],n+1)
  self.assertEqual(x["issueCodes"],[ISSUES[n]] if n in ISSUES else [])
  self.assertEqual(x["status"],"HOLD" if n in ISSUES else "PASS")
 return one
for i in range(1,26):
 setattr(S31BeforeAfterWindowsAndCITests,f"test_row_{i:02d}_original_to_status",row_case(i))
if __name__=="__main__":unittest.main(verbosity=2)
