"""S27 publicly runnable pure-Python QA for the original fictional Alpha first25 demo.
Runs offline in GitHub Actions and native Windows Python 3.12; no Alpha DB needed.
No paid API, browser, network, file upload, model or contact calls.
"""
from __future__ import annotations
import copy,csv,hashlib,html.parser,io,json,pathlib,re,unittest
from urllib.parse import unquote,parse_qs,urlsplit

HERE=pathlib.Path(__file__).resolve().parent
LANDING=HERE.parent/"index.html"
SRC=HERE/"fictional_first25.csv.txt"
DATA=HERE/"first25_issues.json"
PAGE=HERE/"index.html"
SOURCE_SHA="4a2e472e78e9c73666c64fe31c0b19e25aeda62bec25487742e5340a86fa8de0"
REPORT_SHA="f960a87e7545aeef8e3307fc65974ed125d5ae64588047405474556d7ef4b7c4"
JOB_SHA="ffcf7c50d22594265524aef893d0232b9787d39e5920f85cca9ec3d41400bb16"
OWNER_SHA="d699d8b1ebf2446e500f4563a6d4c6afea7ef5af2e44d4036984fcfcb10b9231"
URL="https://helgephoenix.github.io/mira-val-python-data-quality/alpha-first25/"
HOLD={10:"DUPLICATE_PRIMARY_KEY",14:"MISSING_email",21:"UNSAFE_FORMULA_name"}
VALID_CODES=set(HOLD.values())


def sha(raw:bytes)->str:return hashlib.sha256(raw).hexdigest()


class HtmlScan(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tags=[];self.hrefs=[];self.ids=[];self.forms=[];self.scripts=[]
    def handle_starttag(self,tag,attrs):
        p=dict(attrs)
        self.tags.append(tag)
        if tag=="a":self.hrefs.append(p.get("href",""))
        if tag=="form":self.forms.append(p)
        if tag=="script":self.scripts.append(p)
        if p.get("id"):self.ids.append(p["id"])


def independent_audit(source:bytes)->list[dict]:
    text=source.decode("utf-8-sig")
    reader=csv.DictReader(io.StringIO(text,newline=""),strict=True)
    if reader.fieldnames!=["id","name","email","amount"]:
        raise ValueError("BAD_HEADERS")
    seen=set()
    out=[]
    for i,row in enumerate(reader,1):
        if i>25:raise ValueError("TOO_MANY_ROWS")
        reasons=[]
        key=row["id"].strip()
        if not key:reasons.append("EMPTY_PRIMARY_KEY")
        elif key in seen:reasons.append("DUPLICATE_PRIMARY_KEY")
        else:seen.add(key)
        for column in ["name","email"]:
            if not row[column].strip():reasons.append("MISSING_"+column)
        for column,value in row.items():
            if value and (value[0] in "=+@\t\r" or value.lstrip().startswith("=")):
                reasons.append("UNSAFE_FORMULA_"+column)
        for code in reasons:
            if code not in VALID_CODES:raise ValueError("UNKNOWN_ISSUE_CODE")
        out.append({"row":i,"csvLine":i+1,"status":"HOLD" if reasons else "PASS",
                    "issueCodes":sorted(set(reasons))})
    if len(out)!=25:raise ValueError("MISSING_ROWS")
    return out


def verify(data:dict,source:bytes)->None:
    if sha(source)!=SOURCE_SHA:raise ValueError("SOURCE_SHA_MISMATCH")
    if data.get("schema")!="mira.alpha.s27.public.fictional_first25.v1":
        raise ValueError("SCHEMA_MISMATCH")
    if data.get("ownerTaskSHA256")!=OWNER_SHA or data.get("originalSourceSHA256")!=SOURCE_SHA:
        raise ValueError("OWNER_SOURCE_BINDING")
    if data.get("originalJobManifestSHA256")!=JOB_SHA or data.get("originalReportSHA256")!=REPORT_SHA:
        raise ValueError("ORIGINAL_MANIFEST_REPORT_DRIFT")
    if data.get("status")!="DONE_WITH_HOLDS" or data.get("syntheticOnly") is not True:
        raise ValueError("NOT_ACCEPTED_SYNTHETIC_PROOF")
    if data.get("noUpload") is not True or data.get("noNetworkRuntime") is not True or data.get("buyerMessagesSent")!=0:
        raise ValueError("EXTERNAL_SIDE_EFFECT_CLAIM")
    if data.get("rowsAudited")!=25 or data.get("rowsPassed")!=22 or data.get("rowsHeld")!=3:
        raise ValueError("COUNT_CLAIM_DRIFT")
    if data.get("holdRowNumbers")!=[10,14,21]:
        raise ValueError("HOLD_ROW_CLAIM_DRIFT")
    if data.get("columnsChecked")!=["id","name","email"]:
        raise ValueError("SCOPE_DRIFT")
    expected=independent_audit(source)
    given=data.get("results")
    if not isinstance(given,list) or len(given)!=25:
        raise ValueError("ROW_LIST_DRIFT")
    for x,y in zip(expected,given):
        if not isinstance(y,dict):raise ValueError("ROW_TYPE")
        if any(y.get(k)!=x[k] for k in ("row","csvLine","status","issueCodes")):
            raise ValueError("ROW_STATUS_OR_CODES_DRIFT")
        if any(k in y for k in ("key","email","name","amount","value")):
            raise ValueError("RAW_PII_IN_PUBLIC_REPORT")


class S27PublicFirst25ProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=SRC.read_bytes()
        cls.results=json.loads(DATA.read_text(encoding="utf-8"))
        cls.page=PAGE.read_text(encoding="utf-8")
        cls.landing=LANDING.read_text(encoding="utf-8")
        cls.scan=HtmlScan();cls.scan.feed(cls.page)
        cls.lscan=HtmlScan();cls.lscan.feed(cls.landing)
        cls.audited=independent_audit(cls.raw)

    def test_01_full_manifest_verification(self):verify(self.results,self.raw)
    def test_02_original_csv_bytes_match_SHA(self):self.assertEqual(sha(self.raw),SOURCE_SHA)
    def test_03_no_bom_needed(self):self.assertTrue(self.raw.startswith(b"id,name,email,amount\n"))
    def test_04_inert_text_suffix_not_executable_csv(self):self.assertTrue(SRC.name.endswith(".csv.txt"))
    def test_05_exact_25_synthetic_rows(self):self.assertEqual(len(self.audited),25)
    def test_06_exact_22_pass(self):self.assertEqual(sum(r["status"]=="PASS" for r in self.audited),22)
    def test_07_exact_3_hold(self):self.assertEqual(sum(r["status"]=="HOLD" for r in self.audited),3)
    def test_08_correct_hold_indexes(self):self.assertEqual([x["row"] for x in self.audited if x["status"]=="HOLD"],[10,14,21])
    def test_09_correct_source_pin(self):self.assertEqual(self.results["originalSourceSHA256"],SOURCE_SHA)
    def test_10_source_bound_job(self):self.assertEqual(self.results["originalJobManifestSHA256"],JOB_SHA)
    def test_11_immutable_report_pin(self):self.assertEqual(self.results["originalReportSHA256"],REPORT_SHA)
    def test_12_immutable_receipt_has_sha256_shape(self):self.assertRegex(self.results["originalImmutableReceiptSHA256"],r"^[a-f0-9]{64}$")
    def test_13_source_original_rows_not_modified(self):self.assertTrue(self.results["neverModifiedOriginal"])
    def test_14_result_codes_are_allowlisted(self):self.assertTrue(all(set(r["issueCodes"])<=VALID_CODES for r in self.results["results"]))
    def test_15_no_source_values_in_json_results(self):
        for r in self.results["results"]:
            self.assertFalse({"key","name","email","amount","value"} & set(r))
    def test_16_page_marks_not_paid_work(self):self.assertIn("not</strong> a completed client project",self.page)
    def test_17_page_forbids_customer_data(self):self.assertIn("Do not send customer records",self.page)
    def test_18_page_stresses_formula_risk(self):self.assertIn("Never open or import",self.page)
    def test_19_page_no_script_tags(self):self.assertEqual(self.scan.scripts,[])
    def test_20_page_no_forms(self):self.assertEqual(self.scan.forms,[])
    def test_21_page_no_unsafe_uploads(self):self.assertNotRegex(self.page.lower(),r'<input[^>]*type=["\']file')
    def test_22_page_no_auto_redirect(self):self.assertNotIn("http-equiv=\"refresh\"",self.page)
    def test_23_no_remote_resources(self):
        self.assertNotRegex(self.page,r'<(?:img|script|iframe)[^>]+(?:src|href)=')
    def test_24_no_inline_js(self):self.assertNotRegex(self.page.lower(),r'on(?:click|load|submit)\s*=')
    def test_25_csp_disallows_runtime_network(self):self.assertIn("default-src 'none'",self.page)
    def test_26_csp_disallows_form_post(self):self.assertIn("form-action 'none'",self.page)
    def test_27_page_inert_fixture_relative_link(self):self.assertIn("fictional_first25.csv.txt",self.scan.hrefs)
    def test_28_page_result_json_relative_link(self):self.assertIn("first25_issues.json",self.scan.hrefs)
    def test_29_page_has_only_relative_or_mailto_hrefs(self):
        self.assertTrue(all(h.startswith("../") or h in ("fictional_first25.csv.txt","first25_issues.json") or h.startswith("mailto:") for h in self.scan.hrefs))
    def test_30_no_signin_required_for_quote(self):self.assertIn("no GitHub login",self.page)
    def test_31_unified_private_quote_recipient(self):
        m=[h for h in self.scan.hrefs if h.startswith("mailto:")]
        self.assertEqual(len(m),1)
        self.assertTrue(m[0].startswith("mailto:miravaloff@gmail.com?subject="))
    def test_32_private_mailto_is_draft_only(self):self.assertIn("Opening an email draft does not send",self.page)
    def test_33_private_mailto_warning_in_template(self):
        m=[h for h in self.scan.hrefs if h.startswith("mailto:")][0]
        self.assertIn("Do not send customer records",unquote(m))
    def test_34_no_hidden_bcc_or_attachment_mailto(self):
        m=[h for h in self.scan.hrefs if h.startswith("mailto:")][0].lower()
        self.assertNotIn("bcc=",m)
        self.assertNotIn("attach=",m)
    def test_35_webmail_fallback(self):self.assertIn("If no email app opens",self.page)
    def test_36_price_fixed_label_in_demo(self):self.assertIn("$29 fixed-scope",self.page)
    def test_37_legal_size_price_scope(self):self.assertIn("500 rows / 20 columns",self.page)
    def test_38_receipt_does_not_prove_500_rows(self):self.assertIn("not proof that the full paid scope has been delivered",self.page)
    def test_39_model_calls_absent(self):self.assertTrue(self.results["noModelCalls"])
    def test_40_no_buyer_message(self):self.assertEqual(self.results["buyerMessagesSent"],0)
    def test_41_only_invalid_fictional_emails(self):
        for i,line in enumerate(self.raw.decode("utf-8").splitlines()[1:],1):
            values=next(csv.reader([line]))
            self.assertEqual(len(values),4)
            self.assertTrue(values[2]=="" or values[2].endswith("@example.invalid"))
    def test_42_only_literal_fictional_labels(self):
        self.assertTrue(all("Fictional Customer" in line or "=HYPERLINK(nope)" in line for line in self.raw.decode("utf-8").splitlines()[1:]))
    def test_43_spreadsheet_formula_not_rendered_html(self):self.assertNotIn("=HYPERLINK(nope)",self.page)
    def test_44_raw_customer_label_not_rendered_html(self):self.assertNotIn("Fictional Customer 01",self.page)
    def test_45_raw_demo_email_not_rendered_html(self):self.assertNotIn("demo01@example.invalid",self.page)
    def test_46_first25_html_25_body_rows(self):self.assertEqual(self.page.count('<tr class="'),25)
    def test_47_three_held_row_highlights(self):self.assertEqual(self.page.count('<tr class="held">'),3)
    def test_48_twenty_two_pass_row_highlights(self):self.assertEqual(self.page.count('<tr class="passed">'),22)
    def test_49_landing_has_exact_published_link(self):self.assertIn(URL,self.lscan.hrefs)
    def test_50_landing_link_only_once(self):self.assertEqual(self.lscan.hrefs.count(URL),1)
    def test_51_landing_pr45_price_consistent(self):
        card=self.landing.split("<h3>CSV import rescue</h3>",1)[1].split("</article>",1)[0]
        self.assertIn('<span class="price">$29 fixed scope</span>',card)
        self.assertNotIn('<span class="price">from $29</span>',card)
    def test_52_landing_has_original_safe_private_mailto(self):
        card=self.landing.split("<h3>CSV import rescue</h3>",1)[1].split("</article>",1)[0]
        self.assertIn("mailto:miravaloff@gmail.com",card)
        self.assertIn("Opening%20this%20draft",card)
    def test_53_landing_still_20_row_browser_demo(self):self.assertIn("Try the free 20-row fictional-only browser CSV check",self.landing)
    def test_54_landing_other_indicative_prices_unchanged(self):
        for amount in ("from $49","from $99","from $149","from $199"):
            self.assertIn(amount,self.landing)
    def test_55_landing_still_no_direct_uploads(self):self.assertNotRegex(self.landing.lower(),r'<input[^>]*type=["\']file')
    def test_56_bad_source_sha_fails_closed(self):
        with self.assertRaisesRegex(ValueError,"SOURCE_SHA_MISMATCH"):verify(self.results,self.raw+b"x")
    def test_57_bad_status_fails_closed(self):
        x=copy.deepcopy(self.results);x["status"]="DONE"
        with self.assertRaisesRegex(ValueError,"NOT_ACCEPTED_SYNTHETIC_PROOF"):verify(x,self.raw)
    def test_58_bad_owner_sha_fails_closed(self):
        x=copy.deepcopy(self.results);x["ownerTaskSHA256"]="0"*64
        with self.assertRaisesRegex(ValueError,"OWNER_SOURCE_BINDING"):verify(x,self.raw)
    def test_59_forged_pass_count_fails_closed(self):
        x=copy.deepcopy(self.results);x["rowsPassed"]=25
        with self.assertRaisesRegex(ValueError,"COUNT_CLAIM_DRIFT"):verify(x,self.raw)
    def test_60_forged_row_hold_fails_closed(self):
        x=copy.deepcopy(self.results);x["results"][9]["status"]="PASS"
        with self.assertRaisesRegex(ValueError,"ROW_STATUS_OR_CODES_DRIFT"):verify(x,self.raw)
    def test_61_injected_real_email_in_result_fails_closed(self):
        x=copy.deepcopy(self.results);x["results"][0]["email"]="real@example.com"
        with self.assertRaisesRegex(ValueError,"RAW_PII_IN_PUBLIC_REPORT"):verify(x,self.raw)
    def test_62_forged_client_message_fails_closed(self):
        x=copy.deepcopy(self.results);x["buyerMessagesSent"]=1
        with self.assertRaisesRegex(ValueError,"EXTERNAL_SIDE_EFFECT_CLAIM"):verify(x,self.raw)
    def test_63_unauthorized_network_claim_fails_closed(self):
        x=copy.deepcopy(self.results);x["noNetworkRuntime"]=False
        with self.assertRaisesRegex(ValueError,"EXTERNAL_SIDE_EFFECT_CLAIM"):verify(x,self.raw)
    def test_64_bogus_report_sha_fails_closed(self):
        x=copy.deepcopy(self.results);x["originalReportSHA256"]="0"*64
        with self.assertRaisesRegex(ValueError,"ORIGINAL_MANIFEST_REPORT_DRIFT"):verify(x,self.raw)
    def test_65_missing_raw_result_fails_closed(self):
        x=copy.deepcopy(self.results);x["results"].pop()
        with self.assertRaisesRegex(ValueError,"ROW_LIST_DRIFT"):verify(x,self.raw)


def single_row_case(n):
    def check(self):
        r=self.audited[n-1]
        self.assertEqual(r["row"],n)
        self.assertEqual(r["csvLine"],n+1)
        self.assertEqual(r["status"],"HOLD" if n in HOLD else "PASS")
        self.assertEqual(r["issueCodes"],[HOLD[n]] if n in HOLD else [])
        self.assertEqual(self.results["results"][n-1]["status"],r["status"])
    return check


# 25 additional individually reported, named independent row-level test cases.
for n in range(1,26):
    setattr(S27PublicFirst25ProofTests,f"test_row_{n:02d}_source_to_published_receipt",single_row_case(n))

if __name__=="__main__":
    unittest.main(verbosity=2)
