"""C09 independent Windows regression tests for honest public $29/$49 enquiry."""
import copy
import csv
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import offer_link_guard as q

HERE=Path(__file__).resolve().parent
REPO=HERE.parent
HTML=(REPO/"docs"/"index.html").read_bytes()
CSV_DOC=(REPO/"csv_rescue_intake"/"README.md").read_bytes()
INV_DOC=(REPO/"invoice_reconciliation_pilot"/"README.md").read_bytes()
CONTRACT=(HERE/"offer_contract.json").read_bytes()
QUOTE=HERE/"C09_UNSENT_QUOTE_120_WORDS.txt"

def inspect(html=HTML,csv_doc=CSV_DOC,inv_doc=INV_DOC,contract=CONTRACT):
 return q.inspect(html,csv_doc,inv_doc,contract)

def mutate(source,old,new,expected=1):
 text=source.decode("utf-8").replace("\r\n","\n")
 assert text.count(old)==expected,(repr(old),text.count(old))
 return text.replace(old,new,expected).encode("utf-8")

def status(matrix,service,gate):
 records=list(csv.DictReader(io.StringIO(matrix.decode("utf-8"))))
 return [x["status"] for x in records if x["service_id"]==service and x["gate"]==gate][0]

class ConversionQA(unittest.TestCase):
 def test_01_five_gates_per_service_pass(self):
  matrix,report=inspect()
  self.assertEqual(report["status"],"STATIC_CONVERSION_GATES_PASS")
  self.assertEqual((report["gate_count"],report["passed"],report["held"]),(10,10,0))
  self.assertEqual(len(matrix.decode().splitlines()),11)

 def test_02_correct_two_distinct_prices(self):
  _,report=inspect()
  self.assertEqual(report["price_services"],{"csv_29":29,"invoice_49":49})

 def test_03_source_sha256_matches(self):
  matrix,report=inspect()
  self.assertEqual(report["html_sha256"],hashlib.sha256(HTML).hexdigest())
  self.assertEqual(report["csv_readme_sha256"],hashlib.sha256(CSV_DOC).hexdigest())
  self.assertEqual(report["invoice_readme_sha256"],hashlib.sha256(INV_DOC).hexdigest())
  self.assertEqual(report["contract_sha256"],hashlib.sha256(CONTRACT).hexdigest())
  self.assertEqual(report["acceptance_matrix_sha256"],hashlib.sha256(matrix).hexdigest())

 def test_04_byte_identical_repeat(self):
  self.assertEqual(inspect(),inspect())

 def test_05_quote_exact_120_words(self):
  quote=QUOTE.read_text("utf-8")
  self.assertEqual(len(quote.split()),120)
  for marker in ("UNSENT","$29","$49","funded milestone","not guaranteed",
                 "one limited recheck","No buyer reply is assumed"):
   self.assertIn(marker,quote)

 def test_06_quote_contains_no_customer_file(self):
  quote=QUOTE.read_text("utf-8")
  self.assertNotIn("@",quote)
  self.assertNotIn("https:",quote)
  self.assertIn("fictional metadata only",quote)

 def test_07_both_service_proof_links_perfect(self):
  matrix,_=inspect()
  self.assertEqual(status(matrix,"csv_29","PROOF_LINK"),"PASS")
  self.assertEqual(status(matrix,"invoice_49","PROOF_LINK"),"PASS")

 def test_08_both_mailto_subjects_perfect(self):
  matrix,_=inspect()
  self.assertEqual(status(matrix,"csv_29","EMAIL_CTA"),"PASS")
  self.assertEqual(status(matrix,"invoice_49","EMAIL_CTA"),"PASS")

 def test_09_invoice_price_mutation_detected(self):
  changed=mutate(HTML,'<span class="price">from $49</span>',
                 '<span class="price">from $59</span>',2)
  matrix,report=inspect(changed)
  self.assertEqual(status(matrix,"invoice_49","PRICE"),"HOLD")
  self.assertGreater(report["held"],0)

 def test_10_csv_price_mutation_detected(self):
  changed=mutate(HTML,'<span class="price">$29 fixed scope</span>',
                 '<span class="price">$30 fixed scope</span>')
  self.assertEqual(status(inspect(changed)[0],"csv_29","PRICE"),"HOLD")

 def test_11_invoice_readme_missing_price_detected(self):
  changed=mutate(INV_DOC,"from USD 49","from USD 99")
  self.assertEqual(status(inspect(inv_doc=changed)[0],"invoice_49","PRICE"),"HOLD")

 def test_12_invoice_size_limit_missing_detected(self):
  changed=mutate(HTML,"Validation for one authorized UTF-8 invoice CSV (up to 500 rows / 20 columns / 1 MB):",
                 "Validation for one authorized UTF-8 invoice CSV (up to 500 rows / 20 columns):")
  self.assertEqual(status(inspect(changed)[0],"invoice_49","SCOPE"),"HOLD")

 def test_13_csv_row_limit_mutation_detected(self):
  changed=mutate(HTML,"up to 500 rows and 20 columns","up to 5000 rows and 20 columns")
  self.assertEqual(status(inspect(changed)[0],"csv_29","SCOPE"),"HOLD")

 def test_14_invoice_row_limit_mutation_detected(self):
  changed=mutate(HTML,"Validation for one authorized UTF-8 invoice CSV (up to 500 rows / 20 columns / 1 MB):",
                 "Validation for one authorized UTF-8 invoice CSV (up to 999 rows / 20 columns / 1 MB):")
  self.assertEqual(status(inspect(changed)[0],"invoice_49","SCOPE"),"HOLD")

 def test_15_csv_agreed_rules_mutation_detected(self):
  changed=mutate(HTML,"one import issue or apply up to two agreed cleanup rules",
                 "unlimited import issues and all cleanup rules")
  self.assertEqual(status(inspect(changed)[0],"csv_29","SCOPE"),"HOLD")

 def test_16_invoice_tax_wording_mutation_detected(self):
  changed=mutate(HTML,"duplicates, dates, currency, and cent-accurate",
                 "tax assurance and cent-accurate")
  self.assertEqual(status(inspect(changed)[0],"invoice_49","SCOPE"),"HOLD")

 def test_17_invoice_source_link_missing_detected(self):
  old='<a href="https://github.com/helgephoenix/mira-val-python-data-quality/tree/main/invoice_reconciliation_pilot">Inspect the exact invoice source and 26 synthetic Python tests</a>'
  changed=mutate(HTML,old,'<a href="#proof">Inspect the exact invoice source and 26 synthetic Python tests</a>')
  self.assertEqual(status(inspect(changed)[0],"invoice_49","PROOF_LINK"),"HOLD")

 def test_18_csv_source_link_missing_detected(self):
  old='href="https://github.com/helgephoenix/mira-val-python-data-quality/tree/main/csv_rescue_intake"'
  changed=mutate(HTML,old,'href="#proof"')
  self.assertEqual(status(inspect(changed)[0],"csv_29","PROOF_LINK"),"HOLD")

 def test_19_duplicate_invoice_proof_link_detected(self):
  old='<a href="https://github.com/helgephoenix/mira-val-python-data-quality/tree/main/invoice_reconciliation_pilot">Inspect the exact invoice source and 26 synthetic Python tests</a>'
  changed=mutate(HTML,old,old+old)
  self.assertEqual(status(inspect(changed)[0],"invoice_49","PROOF_LINK"),"HOLD")

 def test_20_invoice_subject_missing_price_detected(self):
  changed=mutate(HTML,"subject=USD%2049%20Invoice%20CSV%20validation%20pilot",
                 "subject=Invoice%20CSV%20validation%20pilot")
  self.assertEqual(status(inspect(changed)[0],"invoice_49","EMAIL_CTA"),"HOLD")

 def test_21_csv_subject_missing_price_detected(self):
  changed=mutate(HTML,"subject=USD%2029%20CSV%20import%20rescue%20pilot",
                 "subject=CSV%20import%20rescue%20pilot")
  self.assertEqual(status(inspect(changed)[0],"csv_29","EMAIL_CTA"),"HOLD")

 def test_22_wrong_recipient_is_held(self):
  changed=mutate(HTML,"mailto:miravaloff@gmail.com?subject=USD%2049",
                 "mailto:unapproved@example.invalid?subject=USD%2049")
  self.assertEqual(status(inspect(changed)[0],"invoice_49","EMAIL_CTA"),"HOLD")

 def test_23_missing_csv_privacy_warning_is_held(self):
  changed=mutate(HTML,"Do%20not%20attach%20actual%20customer%20records",
                 "Please%20attach%20actual%20customer%20records")
  self.assertEqual(status(inspect(changed)[0],"csv_29","EMAIL_CTA"),"HOLD")

 def test_24_missing_signin_disclosure_is_held(self):
  changed=HTML.decode("utf-8").replace("GitHub quote (sign-in required)","GitHub quote")
  self.assertNotEqual(changed.encode(),HTML)
  matrix,_=inspect(changed.encode())
  for sid in ("csv_29","invoice_49"):
   self.assertEqual(status(matrix,sid,"SAFETY"),"HOLD")

 def test_25_missing_public_disclosure_is_held(self):
  changed=mutate(HTML,"GitHub enquiries are public","Enquiries are confidential")
  matrix,_=inspect(changed)
  for sid in ("csv_29","invoice_49"):
   self.assertEqual(status(matrix,sid,"SAFETY"),"HOLD")

 def test_26_missing_funded_milestone_is_held(self):
  raw=HTML.decode("utf-8").replace("funded milestone","unapproved task")
  self.assertNotEqual(raw.encode(),HTML)
  matrix,_=inspect(raw.encode())
  for sid in ("csv_29","invoice_49"):
   self.assertEqual(status(matrix,sid,"SAFETY"),"HOLD")

 def test_27_malicious_js_href_is_held(self):
  old='href="https://github.com/helgephoenix/mira-val-python-data-quality/tree/main/csv_rescue_intake"'
  changed=mutate(HTML,old,'href="javascript:alert(1)"')
  matrix,_=inspect(changed)
  self.assertEqual(status(matrix,"csv_29","PROOF_LINK"),"HOLD")
  self.assertEqual(status(matrix,"csv_29","SAFETY"),"HOLD")

 def test_28_invoice_service_removed_is_held(self):
  raw=HTML.decode("utf-8")
  start=raw.index('<article class="service">',raw.index("<h3>CSV import rescue"))
  end=raw.index("</article>",start)+len("</article>")
  changed=(raw[:start]+raw[end:]).encode()
  _,result=inspect(changed)
  self.assertGreaterEqual(result["held"],5)

 def test_29_duplicate_service_card_is_held(self):
  raw=HTML.decode("utf-8")
  pos=raw.index('<article class="service">')
  end=raw.index("</article>",pos)+len("</article>")
  changed=(raw[:end]+raw[pos:end]+raw[end:]).encode()
  matrix,_=inspect(changed)
  self.assertEqual(status(matrix,"csv_29","PRICE"),"HOLD")

 def test_30_illegal_contract_price_fail_closed(self):
  contract=json.loads(CONTRACT)
  contract["services"][0]["price_usd"]=99
  with self.assertRaisesRegex(q.ScopeHold,"CONTRACT_NOT_SOURCE_BOUND"):
   inspect(contract=json.dumps(contract).encode())

 def test_31_unknown_contract_field_fail_closed(self):
  contract=json.loads(CONTRACT)
  contract["services"][0]["buyer_token"]="PRIVATE"
  with self.assertRaisesRegex(q.ScopeHold,"UNKNOWN_SERVICE_FIELDS"):
   inspect(contract=json.dumps(contract).encode())

 def test_32_duplicate_service_id_fail_closed(self):
  contract=json.loads(CONTRACT)
  contract["services"][1]["id"]="csv_29"
  with self.assertRaisesRegex(q.ScopeHold,"UNEXPECTED_SERVICE_IDS"):
   inspect(contract=json.dumps(contract).encode())

 def test_33_invalid_json_fail_closed(self):
  with self.assertRaisesRegex(q.ScopeHold,"INVALID_CONTRACT_JSON"):
   inspect(contract=b"{bad json")

 def test_34_utf8_bom_supported(self):
  data=bytes((239,187,191))+HTML
  self.assertEqual(inspect(html=data)[1]["held"],0)

 def test_35_crlf_supported(self):
  raw=HTML.replace(b"\r\n",b"\n").replace(b"\n",b"\r\n")
  self.assertEqual(inspect(html=raw)[1]["held"],0)

 def test_36_binary_html_fail_closed(self):
  with self.assertRaisesRegex(q.ScopeHold,"BINARY_INPUT"):
   inspect(html=HTML+b"\x00")

 def test_37_oversize_html_fail_closed(self):
  with self.assertRaisesRegex(q.ScopeHold,"OVERSIZE_STATIC_INPUT"):
   inspect(html=HTML+b" "*100000)

 def test_38_invalid_utf8_fail_closed(self):
  with self.assertRaisesRegex(q.ScopeHold,"EXPECTED_UTF8"):
   inspect(html=HTML+b"\xff")

 def test_39_cli_writes_exact_two_local_reports(self):
  with tempfile.TemporaryDirectory() as td:
   out=Path(td)/"out"
   p=subprocess.run([sys.executable,"-B",str(HERE/"offer_link_guard.py"),
    "--repo-root",str(REPO),"--out",str(out)],capture_output=True,
    text=True,timeout=10)
   self.assertEqual(p.returncode,0,p.stderr)
   self.assertEqual(json.loads(p.stdout)["passed"],10)
   self.assertEqual({x.name for x in out.iterdir()},{"summary.json","acceptance_matrix.csv"})
   self.assertEqual(json.loads((out/"summary.json").read_text())["status"],
                    "STATIC_CONVERSION_GATES_PASS")

 def test_40_cli_nonexistent_repo_holds(self):
  with tempfile.TemporaryDirectory() as td:
   p=subprocess.run([sys.executable,"-B",str(HERE/"offer_link_guard.py"),
    "--repo-root",str(Path(td)/"missing"),"--out",str(Path(td)/"out")],
    capture_output=True,text=True,timeout=10)
   self.assertEqual(p.returncode,2)
   self.assertIn("VALID_LOCAL_REPOSITORY_REQUIRED",p.stdout)
   self.assertFalse((Path(td)/"out").exists())

 def test_41_sources_unchanged_after_actual_cli(self):
  with tempfile.TemporaryDirectory() as td:
   originals=[hashlib.sha256((REPO/x).read_bytes()).hexdigest() for x in q.SOURCE_FILES]
   q.run(REPO,Path(td)/"out")
   self.assertEqual(originals,[hashlib.sha256((REPO/x).read_bytes()).hexdigest() for x in q.SOURCE_FILES])

 def test_42_output_no_real_buyer_or_payout_claim(self):
  _,report=inspect()
  for field in ("live_site_executed","email_sent","customer_data_used",
                "buyer_verified","client_funded","work_may_start"):
   self.assertIs(report[field],False)
  self.assertTrue(report["no_guarantee_of_sales_or_conversion"])

 def test_43_exact_five_gate_schema(self):
  matrix,_=inspect()
  rows=list(csv.DictReader(io.StringIO(matrix.decode())))
  self.assertEqual(len(rows),10)
  for sid in q.SERVICE_IDS:
   self.assertEqual({r["gate"] for r in rows if r["service_id"]==sid},set(q.GATES))
   self.assertTrue(all(r["reason_code"]=="VERIFIED_STATIC_ONLY" for r in rows if r["service_id"]==sid))

 def test_44_no_network_email_or_payment_runtime(self):
  source=(HERE/"offer_link_guard.py").read_text("utf-8")
  for marker in ("urllib.request","socket.socket(","smtplib.SMTP","requests.post(","subprocess.run("):
   self.assertNotIn(marker,source)


# S17 one proven buyer-conversion defect: public issue dropdown previously
# bundled Excel/XLSX into a USD29 offer intended exclusively for UTF-8 CSV.
ISSUE_FORM=(REPO/".github"/"ISSUE_TEMPLATE"/"paid_pilot_enquiry.yml").read_bytes()
PAID_TERMS=(REPO/"PAID_PILOTS.md").read_text("utf-8")
CSV_SCOPE=CSV_DOC.decode("utf-8")
INVOICE_SCOPE=INV_DOC.decode("utf-8")
S17_CSV='CSV import rescue (one UTF-8 CSV; from USD 29)'
S17_XLSX='Excel/XLSX cleanup or conversion (separate quote; not included in USD 29 CSV pilot)'
S17_OLD='CSV / Excel import cleanup (entry pilot from USD 29)'
def s17_scope_contract(blob:bytes)->bool:
 try:source=blob.decode("utf-8")
 except UnicodeDecodeError:return False
 return (source.count('        - "'+S17_CSV+'"')==1
         and source.count('        - "'+S17_XLSX+'"')==1
         and S17_OLD not in source)

class S17BuyerConversionScope(unittest.TestCase):
 def test_45_public_dropdown_two_distinct_services(self):
  self.assertTrue(s17_scope_contract(ISSUE_FORM))
 def test_46_legacy_price_conflation_absent(self):
  self.assertNotIn(S17_OLD,ISSUE_FORM.decode("utf-8"))
 def test_47_usd29_one_csv_file_explicit(self):
  self.assertIn("one UTF-8 CSV; from USD 29",ISSUE_FORM.decode("utf-8"))
 def test_48_excel_separately_quoted(self):
  self.assertIn("Excel/XLSX cleanup or conversion (separate quote",ISSUE_FORM.decode("utf-8"))
 def test_49_excel_not_automatically_usd29(self):
  self.assertIn("not included in USD 29 CSV pilot",ISSUE_FORM.decode("utf-8"))
 def test_50_published_csv29_contract_untouched(self):
  self.assertIn("Entry-level paid pilot — USD 29",PAID_TERMS)
  self.assertIn("one client-authorized UTF-8 CSV",CSV_SCOPE)
 def test_51_original_terms_exclude_proprietary_excel(self):
  self.assertIn("proprietary Excel/macros",PAID_TERMS)
 def test_52_invoice_49_stays_its_own_scope(self):
  self.assertIn('Invoice CSV validation (from USD 49)',ISSUE_FORM.decode("utf-8"))
  self.assertIn("from USD 49 for one authorized invoice CSV validation only",INVOICE_SCOPE)
 def test_53_budget_undecided_is_still_supported(self):
  self.assertIn('"Need a quote before deciding"',ISSUE_FORM.decode("utf-8"))
 def test_54_public_privacy_disclosure_retained(self):
  source=ISSUE_FORM.decode("utf-8")
  for marker in ("This request is PUBLIC","Do not include names of customers",
                 "Do not include", "real invoices","credentials",
                 "Use fictional or redacted examples only"):
   self.assertIn(marker,source)
 def test_55_not_an_order_or_funded_engagement(self):
  self.assertIn("no order is accepted, funded, or started by submitting it",ISSUE_FORM.decode("utf-8"))
 def test_56_no_login_quote_route_retained(self):
  landing=HTML.decode("utf-8")
  self.assertIn("Email for a quote (no GitHub account)",landing)
  self.assertIn("mailto:miravaloff@gmail.com?subject=Mira%20Val%20pilot%20quote",landing)
 def test_57_mutated_old_wrong_option_fails_guard(self):
  mutated=ISSUE_FORM.replace(('        - "'+S17_XLSX+'"').encode(),
      ('        - "'+S17_OLD+'"').encode())
  self.assertFalse(s17_scope_contract(mutated))
 def test_58_mutated_missing_excel_service_fails_guard(self):
  mutated=ISSUE_FORM.replace(('        - "'+S17_XLSX+'"').encode(),b'')
  self.assertFalse(s17_scope_contract(mutated))
 def test_59_mutated_excess_excel_price_claim_fails_guard(self):
  mutated=ISSUE_FORM.replace(('        - "'+S17_XLSX+'"').encode(),
       b'        - "Excel/XLSX cleanup (from USD 29)"')
  self.assertFalse(s17_scope_contract(mutated))
 def test_60_public_form_source_is_synthetic_only(self):
  source=ISSUE_FORM.decode("utf-8")
  self.assertIn("Use fictional or redacted examples only.",source)

if __name__=="__main__":
 unittest.main(verbosity=2)
