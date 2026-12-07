#!/usr/bin/env python3
"""Offline self-check of a SYNTHETIC QA portfolio example; no website/API."""
from __future__ import annotations
import csv,json,pathlib,re,sys
MATRIX_FIELDS=["case_id","layer","area","scenario","preconditions","steps","expected","synthetic_observed","synthetic_status","severity","bug_id"]
BUG_FIELDS=["bug_id","case_id","title","severity","priority","environment","preconditions","steps_to_reproduce","expected","synthetic_actual","impact","suggested_fix","synthetic_state"]
LAYERS={"Next.js UI","Node.js API","Razorpay test-double"}
STATUS={"SYNTHETIC_PASS","SYNTHETIC_FAIL"}
PRIORITIES={"CRITICAL":"P0","HIGH":"P1","MEDIUM":"P2","LOW":"P3"}
class DemoValidationError(ValueError):pass
def ensure(ok,explanation,checks=None):
 if not ok:raise DemoValidationError(explanation)
 if checks is not None:checks.append(explanation)
def read_csv(root,name,fields):
 path=pathlib.Path(root)/name
 ensure(path.is_file() and not path.is_symlink(),"Missing regular file "+name)
 ensure(0<path.stat().st_size<120000,"Invalid file size "+name)
 with path.open("r",encoding="utf-8-sig",newline="") as stream:
  reader=csv.DictReader(stream)
  ensure(reader.fieldnames==fields,"CSV header mismatch "+name)
  rows=list(reader)
 ensure(all(None not in row and None not in row.values() for row in rows),
        "Malformed CSV row "+name)
 return rows
def step_count(text):
 parts=[part.strip() for part in text.split("|")]
 return len(parts) if all(part.startswith(str(i)+". ") and len(part)>9 for i,part in enumerate(parts,1)) else 0
def validate_tables(cases,bugs,readme):
 """Pure validation; negative unit tests can mutate memory, never real files."""
 checks=[]
 # Check the currently published, buyer-readable README language, not retired
 # exact legacy phrases. Formatting/case variations cannot silently bypass a gate.
 normalized=re.sub(r"\s+"," ",readme.replace("**","").replace(chr(96),"")).casefold()
 ensure("public, self-initiated portfolio sample" in normalized and
        "not a client delivery" in normalized,
        "Mandatory synthetic disclaimer",checks)
 ensure("did not call razorpay" in normalized,
        "No sandbox use disclaimer",checks)
 ensure("no real test work starts until" in normalized and
        "payment arrangements are agreed" in normalized,
        "Paid pilot and authorization gate",checks)
 ensure("12 agreed staging test cases" in normalized and
        "reproducible bug reports" in normalized and
        "acceptance is the delivery of evidence" in normalized,
        "Milestone acceptance artifacts",checks)
 ensure(len(cases)==16,"Exactly 16 illustrative cases",checks)
 ensure(len(bugs)==6,"Exactly six fictional bug reports",checks)
 ensure(len({c.get("case_id") for c in cases})==len(cases),
        "Unique test IDs",checks)
 ensure(len({b.get("bug_id") for b in bugs})==len(bugs),
        "Unique bug IDs",checks)
 by_case={c["case_id"]:c for c in cases}
 failed={}
 for c in cases:
  cid=c["case_id"]
  ensure(bool(re.fullmatch(r"AQ-SYN-\d{2}",cid)),"Synthetic case ID "+cid,checks)
  ensure(c["layer"] in LAYERS,"Layer "+cid,checks)
  ensure(len(c["area"])>=4 and len(c["scenario"])>=12,
         "Meaningful area/scenario "+cid,checks)
  ensure(len(c["preconditions"])>=25,"Preconditions "+cid,checks)
  ensure(step_count(c["steps"])>=4,"Four ordered, reproducible steps "+cid,checks)
  ensure(len(c["expected"])>=25 and len(c["synthetic_observed"])>=20,
         "Expected and fictional observed details "+cid,checks)
  ensure(c["synthetic_status"] in STATUS,"Explicit synthetic status "+cid,checks)
  ensure(c["expected"]!=c["synthetic_observed"],
         "Expected vs synthetic-observed separately specified "+cid,checks)
  if c["synthetic_status"]=="SYNTHETIC_PASS":
   ensure(c["severity"]=="NONE" and c["bug_id"]=="",
          "No invented bug on synthetic pass "+cid,checks)
  else:
   ensure(c["severity"] in PRIORITIES and c["bug_id"].startswith("BUG-SYN-"),
          "Severity and bug linkage on synthetic fail "+cid,checks)
   ensure(c["bug_id"] not in failed,"Unique failing case linkage "+cid,checks)
   failed[c["bug_id"]]=c
  text=" ".join(str(x) for x in c.values()).lower()
  ensure(not any(term in text for term in
   ("https://","http://","sk_live_","rzp_live_","production checkout")),
   "No live endpoint/credential "+cid,checks)
 ensure(set(c["layer"] for c in cases)==LAYERS,
        "Next.js / Node.js / payment test-double coverage",checks)
 ensure(sum(c["synthetic_status"]=="SYNTHETIC_FAIL" for c in cases)==6,
        "Six fictional failure examples",checks)
 ensure(sum(c["synthetic_status"]=="SYNTHETIC_PASS" for c in cases)==10,
        "Ten fictional passing examples",checks)
 ensure(set(failed)==set(b["bug_id"] for b in bugs),
        "One bug per failing case, no orphans",checks)
 for b in bugs:
  bid=b["bug_id"];cid=b["case_id"]
  ensure(bool(re.fullmatch(r"BUG-SYN-\d{3}",bid)),"Synthetic bug ID "+bid,checks)
  ensure(cid in by_case and by_case[cid]["bug_id"]==bid,
         "Bug references failing test "+bid,checks)
  c=by_case[cid]
  ensure(c["synthetic_status"]=="SYNTHETIC_FAIL",
         "Bug may only reference synthetic failure "+bid,checks)
  ensure(b["title"]==c["scenario"],"Matching scenario "+bid,checks)
  ensure(b["severity"]==c["severity"] and b["severity"] in PRIORITIES,
         "Matching severity "+bid,checks)
  ensure(b["priority"]==PRIORITIES[b["severity"]],
         "Severity to priority mapping "+bid,checks)
  ensure("Fictional" in b["environment"] and "TEST-DOUBLE" in b["environment"],
         "Synthetic execution environment "+bid,checks)
  ensure(b["preconditions"]==c["preconditions"],
         "Bug preconditions reproduce case "+bid,checks)
  ensure(b["steps_to_reproduce"]==c["steps"] and step_count(b["steps_to_reproduce"])>=4,
         "Bug has matching four-step repro "+bid,checks)
  ensure(b["expected"]==c["expected"] and b["synthetic_actual"]==c["synthetic_observed"],
         "Bug expected/fictional actual match test "+bid,checks)
  ensure(len(b["impact"])>=20 and len(b["suggested_fix"])>=25,
         "Impact and remediation useful "+bid,checks)
  ensure(b["synthetic_state"]=="SYNTHETIC_OPEN",
         "Bug explicitly fictional "+bid,checks)
 ensure(any(b["severity"]=="CRITICAL" for b in bugs),
        "Critical-risk illustration included",checks)
 ensure("$99 for a bounded pilot" in normalized and
        "not an accepted customer contract" in normalized,
        "Quote clearly nonbinding",checks)
 return {"status":"VALID_SYNTHETIC_PORTFOLIO_DATA",
         "cases":len(cases),"illustrative_pass":10,"illustrative_fail":6,
         "bug_reports":len(bugs),"checks_passed":len(checks),
         "real_website_tested":False,"razorpay_sandbox_called":False,
         "real_payment_confirmed":False,"buyer_authorization_claimed":False,
         "requires_no_external_network":True}
def validate_root(root):
 root=pathlib.Path(root).resolve(strict=True)
 cases=read_csv(root,"synthetic_test_matrix.csv",MATRIX_FIELDS)
 bugs=read_csv(root,"synthetic_bug_reports.csv",BUG_FIELDS)
 readme_path=root/"README.md"
 ensure(readme_path.is_file() and not readme_path.is_symlink(),"README missing")
 return validate_tables(cases,bugs,readme_path.read_text(encoding="utf-8"))
def main():
 target=pathlib.Path(sys.argv[1]) if len(sys.argv)==2 else pathlib.Path(__file__).parent
 try:
  result=validate_root(target)
  print(json.dumps(result,sort_keys=True))
  return 0
 except (DemoValidationError,OSError,UnicodeError,csv.Error) as exc:
  print(json.dumps({"status":"INVALID_SYNTHETIC_DEMO","reason":str(exc),
       "real_website_tested":False},sort_keys=True),file=sys.stderr)
  return 2
if __name__=="__main__":sys.exit(main())
