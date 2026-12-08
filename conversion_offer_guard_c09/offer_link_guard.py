"""C09 original offline $29/$49 landing CTA and proof-link QA, Python stdlib.

Reads only fixed repository HTML, README and fictional offer contract.
No network, email, bids, customers, money, identity or live click tests.
"""
from __future__ import annotations
import argparse,csv,hashlib,io,json,os,re,sys,tempfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit,parse_qs

SCHEMA="mira.c09.synthetic_offer_link_contract.v1"
GATES=("PRICE","SCOPE","PROOF_LINK","EMAIL_CTA","SAFETY")
SERVICE_IDS=("csv_29","invoice_49")
SOURCE_FILES=("docs/index.html","csv_rescue_intake/README.md",
              "invoice_reconciliation_pilot/README.md",
              "conversion_offer_guard_c09/offer_contract.json")
CANONICAL={
 "csv_29":("CSV import rescue",29,"csv_rescue_intake/README.md",
  "https://github.com/helgephoenix/mira-val-python-data-quality/tree/main/csv_rescue_intake"),
 "invoice_49":("Invoice reconciliation",49,"invoice_reconciliation_pilot/README.md",
  "https://github.com/helgephoenix/mira-val-python-data-quality/tree/main/invoice_reconciliation_pilot")
}
class ScopeHold(ValueError):
 def __init__(self,reason):super().__init__(reason);self.reason=reason
def sha(data):return hashlib.sha256(data).hexdigest()
def decode(raw,cap=80000):
 if len(raw)>cap:raise ScopeHold("OVERSIZE_STATIC_INPUT")
 if b"\x00" in raw:raise ScopeHold("BINARY_INPUT")
 try:return raw.decode("utf-8-sig")
 except UnicodeError:raise ScopeHold("EXPECTED_UTF8") from None

class CardHTML(HTMLParser):
 def __init__(self):
  super().__init__(convert_charrefs=True)
  self.cards=[];self.current=None;self.global_text=[];self.all_links=[]
  self.is_title=False;self.is_price=False;self.nested=False
 def handle_starttag(self,tag,attrs):
  attr=dict(attrs)
  if tag=="article" and "service" in attr.get("class","").split():
   if self.current is not None:self.nested=True
   self.current={"title_text":[],"price_text":[],"full_text":[],
                 "links":[],"title_count":0,"price_count":0}
  if self.current is not None and tag=="h3":
   self.current["title_count"]+=1;self.is_title=True
  if self.current is not None and tag=="span" and "price" in attr.get("class","").split():
   self.current["price_count"]+=1;self.is_price=True
  if tag=="a":
   href=attr.get("href","")
   self.all_links.append(href)
   if self.current is not None:self.current["links"].append(href)
 def handle_data(self,data):
  if data.strip():
   self.global_text.append(data.strip())
   if self.current is not None:
    self.current["full_text"].append(data.strip())
    if self.is_title:self.current["title_text"].append(data.strip())
    if self.is_price:self.current["price_text"].append(data.strip())
 def handle_endtag(self,tag):
  if tag=="h3":self.is_title=False
  if tag=="span":self.is_price=False
  if tag=="article" and self.current is not None:
   card=self.current
   card["title"]=" ".join(card.pop("title_text")).strip()
   card["price"]=" ".join(card.pop("price_text")).strip()
   card["text"]=" ".join(card.pop("full_text"))
   self.cards.append(card);self.current=None

def parse_contract(raw):
 try:contract=json.loads(decode(raw,8192))
 except json.JSONDecodeError:raise ScopeHold("INVALID_CONTRACT_JSON") from None
 if type(contract) is not dict or set(contract)!={"schema","caveat","services"}:
  raise ScopeHold("UNKNOWN_CONTRACT_FIELDS")
 if contract["schema"]!=SCHEMA or type(contract["services"]) is not list or len(contract["services"])!=2:
  raise ScopeHold("CONTRACT_SCHEMA_MISMATCH")
 if tuple(x.get("id") for x in contract["services"] if type(x) is dict)!=SERVICE_IDS:
  raise ScopeHold("UNEXPECTED_SERVICE_IDS")
 for item in contract["services"]:
  if type(item) is not dict or set(item)!={"id","title","price_usd","max_rows","max_columns",
       "max_megabytes","proof_url","mailto_address","mailto_subject",
       "repo_readme","scope_keywords"}:
   raise ScopeHold("UNKNOWN_SERVICE_FIELDS")
  title,price,doc,url=CANONICAL[item["id"]]
  if (item["title"]!=title or type(item["price_usd"]) is not int or
      item["price_usd"]!=price or item["repo_readme"]!=doc or
      item["proof_url"]!=url or item["max_rows"]!=500 or item["max_columns"]!=20 or
      item["max_megabytes"]!=(1 if item["id"]=="invoice_49" else None) or
      item["mailto_address"]!="miravaloff@gmail.com" or
      item["mailto_subject"] != ("USD 49 Invoice CSV validation pilot"
                                 if item["id"]=="invoice_49" else
                                 "USD 29 CSV import rescue pilot") or
      type(item["scope_keywords"]) is not list or
      not all(isinstance(s,str) and 2<len(s)<=50 for s in item["scope_keywords"])):
   raise ScopeHold("CONTRACT_NOT_SOURCE_BOUND")
 return contract

def inspect(html_bytes,csv_readme,invoice_readme,contract_bytes):
 html=decode(html_bytes)
 docs={"csv_29":decode(csv_readme),"invoice_49":decode(invoice_readme)}
 contract=parse_contract(contract_bytes)
 parsed=CardHTML();parsed.feed(html);parsed.close()
 if parsed.current is not None or parsed.nested:raise ScopeHold("INVALID_ARTICLE_STRUCTURE")
 global_text=" ".join(parsed.global_text).casefold()
 rows=[]
 def add(sid,gate,ok,code):
  rows.append((sid,gate,"PASS" if ok else "HOLD","VERIFIED_STATIC_ONLY" if ok else code))
 for item in contract["services"]:
  sid=item["id"]
  matched=[c for c in parsed.cards if c["title"]==item["title"]]
  card=matched[0] if len(matched)==1 else None
  text=card["text"].casefold() if card else ""
  doc=docs[sid].casefold()
  links=card["links"] if card else []
  price_ok=(card is not None and card["title_count"]==1 and
   card["price_count"]==1 and
   card["price"]==("$29 fixed scope" if sid=="csv_29" else "from $49") and
   "from" in doc and str(item["price_usd"]) in doc)
  add(sid,"PRICE",price_ok,"PRICE_TITLE_OR_CARD_COUNT_DRIFT")
  scope_ok=(card is not None and re.search(r"\b500\s+rows\b",text) is not None
   and re.search(r"\b20\s+columns\b",text) is not None
   and all(k.casefold() in text for k in item["scope_keywords"])
   and re.search(r"\b500\b",doc) is not None
   and re.search(r"\b20\b",doc) is not None
   and (sid!="invoice_49" or (
    re.search(r"\b1\s*mb\b",text) is not None
    and re.search(r"\b1\s*mb\b",doc) is not None)))
  add(sid,"SCOPE",scope_ok,"ROW_COLUMN_SIZE_OR_RULE_DISCLOSURE_DRIFT")
  proof_ok=(card is not None and links.count(item["proof_url"])==1
    and "synthetic" in doc and ("not" in doc or "no customer" in doc))
  add(sid,"PROOF_LINK",proof_ok,"DIRECT_VERIFIABLE_EXAMPLE_LINK_MISSING")
  mailto=[h for h in links if h.startswith("mailto:")]
  email_ok=False
  if len(mailto)==1:
   u=urlsplit(mailto[0]);query=parse_qs(u.query,keep_blank_values=True)
   body=query.get("body",[""])[0].casefold()
   safe_warning=("do not attach actual customer records"
                 if sid=="csv_29" else "do not send customer records")
   safe_draft=("opening this draft neither sends"
               if sid=="csv_29" else "opening a draft does not send")
   safe_body=(50<=len(body)<=2500 and "(unsent)" in body
              and safe_warning in body and safe_draft in body
              and ("confidential files" in body if sid=="csv_29" else "passwords" in body))
   email_ok=(u.scheme=="mailto" and u.path==item["mailto_address"]
    and set(query)=={"subject","body"} and safe_body and
    query.get("subject")==[item["mailto_subject"]] and "#" not in mailto[0])
  add(sid,"EMAIL_CTA",email_ok,"EMAIL_ROUTE_OR_CLEAR_PRICE_SUBJECT_DRIFT")
  safety_ok=(card is not None and "github quote (sign-in required)" in global_text
   and "github enquiries are public" in global_text
   and "never customer data" in global_text
   and "funded milestone" in global_text
   and any(k in doc for k in ("no client data","no customer data","no real","fictional"))
   and all(not h.lower().startswith(("javascript:","data:","http://")) for h in links))
  add(sid,"SAFETY",safety_ok,"INBOUND_PRIVACY_AUTH_OR_FUNDING_GUARD_DRIFT")
 rows.sort(key=lambda x:(SERVICE_IDS.index(x[0]),GATES.index(x[1])))
 dest=io.StringIO(newline="")
 writer=csv.writer(dest,lineterminator="\n")
 writer.writerow(("service_id","gate","status","reason_code"))
 writer.writerows(rows)
 matrix=dest.getvalue().encode()
 held=[{"service_id":x[0],"gate":x[1],"reason_code":x[3]} for x in rows if x[2]!="PASS"]
 report={"schema":SCHEMA,
  "status":"STATIC_CONVERSION_GATES_PASS" if not held else "HOLD_CONVERSION_COPY_DRIFT",
  "price_services":{"csv_29":29,"invoice_49":49},
  "gate_count":len(rows),"passed":len(rows)-len(held),
  "held":len(held),"held_gates":held,
  "html_sha256":sha(html_bytes),"csv_readme_sha256":sha(csv_readme),
  "invoice_readme_sha256":sha(invoice_readme),
  "contract_sha256":sha(contract_bytes),"acceptance_matrix_sha256":sha(matrix),
  "live_site_executed":False,"email_sent":False,
  "customer_data_used":False,"buyer_verified":False,
  "client_funded":False,"work_may_start":False,
  "no_guarantee_of_sales_or_conversion":True,
  "note":"Local static HTML link and disclosure QA only; not deliverability or live user journey QA."
 }
 return matrix,report

def atomic(path,data):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(prefix=".c09-",dir=path.parent)
 try:
  with os.fdopen(fd,"wb") as stream:
   stream.write(data);stream.flush();os.fsync(stream.fileno())
  os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)

def run(repo_root,outdir):
 if repo_root.is_symlink() or not repo_root.is_dir():raise ScopeHold("VALID_LOCAL_REPOSITORY_REQUIRED")
 if outdir.is_symlink() or (outdir.exists() and not outdir.is_dir()):
  raise ScopeHold("UNSAFE_OUTPUT_DIRECTORY")
 sources={}
 for rel in SOURCE_FILES:
  p=repo_root/rel
  if p.is_symlink() or not p.is_file():raise ScopeHold("MISSING_OR_SYMLINK_SOURCE")
  if any((outdir/name).resolve()==p.resolve() or (outdir/name).is_symlink()
         for name in ("acceptance_matrix.csv","summary.json")):
   raise ScopeHold("OUTPUT_OVERLAPS_SOURCE")
  sources[rel]=p.read_bytes()
 matrix,report=inspect(*(sources[x] for x in SOURCE_FILES))
 atomic(outdir/"acceptance_matrix.csv",matrix)
 atomic(outdir/"summary.json",(json.dumps(report,indent=2,sort_keys=True)+"\n").encode())
 return report

def cli(argv=None):
 parser=argparse.ArgumentParser(description="Offline static QA of public $29/$49 proof links and email CTAs")
 parser.add_argument("--repo-root",type=Path,required=True)
 parser.add_argument("--out",type=Path,required=True)
 args=parser.parse_args(argv)
 try:result=run(args.repo_root,args.out)
 except ScopeHold as exc:
  print(json.dumps({"status":"HOLD","reason_code":exc.reason,"buyer_verified":False},sort_keys=True));return 2
 except OSError:
  print(json.dumps({"status":"HOLD","reason_code":"IO_ERROR","buyer_verified":False},sort_keys=True));return 2
 print(json.dumps({"status":result["status"],"gates":result["gate_count"],
  "passed":result["passed"],"held":result["held"],
  "matrix_sha256":result["acceptance_matrix_sha256"],
  "email_sent":False,"work_may_start":False},sort_keys=True))
 return 0 if result["held"]==0 else 1
if __name__=="__main__":sys.exit(cli())
