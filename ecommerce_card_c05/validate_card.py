"""C05 static HTML product card QA; stdlib only. No browser, customer or network."""
from __future__ import annotations
import argparse, csv, hashlib, io, json, os, re, sys, tempfile
from html.parser import HTMLParser
from pathlib import Path

VERSION = "mira.c05.synthetic.product_card.v1"
VOID = {"area","base","br","col","embed","hr","img","input","link","meta","param","source","track","wbr"}
BUGS = {
 "IMAGE_ALT_MISSING":("MEDIUM","Open broken fixture; inspect img alt attribute.","Descriptive nonempty synthetic art alt.","Image alternative is missing."),
 "IMAGE_RIGHTS_UNVERIFIED":("MEDIUM","Inspect img data-image-rights and data-image-license.","Original synthetic artwork with rights flag.","Rights attestation is missing."),
 "DISCOUNT_INCONSISTENT":("MEDIUM","Compare list price 50, sale price 40 and displayed discount.","Exactly 20% off the displayed list price.","Discount label or metadata disagrees."),
 "RADIO_LABEL_MISSING":("MEDIUM","Tab to shade choices; inspect radio labels for each id.","Every keyboard-selectable shade has a linked label.","One radio has no linked label."),
 "OUT_OF_STOCK_PREVIEW_ENABLED":("HIGH","Load broken fixture with zero-stock Sand checked; inspect preview disabled.","Preview disabled when selected stock is zero.","Zero-stock selection initially permits preview."),
 "CHECKOUT_ENABLED":("HIGH","Inspect checkout button disabled state.","Checkout disabled for all variants in a synthetic demo.","Checkout button is not disabled."),
 "PRICE_VALUE_INVALID":("MEDIUM","Inspect list and sale amounts and visible text.","Positive consistent USD prices in exact cents.","One price or display is inconsistent."),
 "KEYBOARD_SELECTION_INVALID":("HIGH","Inspect native radio ids, shared name and change handler.","Three keyboard radios, one checked and a change listener.","Keyboard contract incomplete."),
 "STOCK_DATA_INVALID":("HIGH","Inspect data-stock on each radio.","Only integer nonnegative synthetic stock counts.","Invalid stock value."),
 "STOCK_FEEDBACK_INACCESSIBLE":("MEDIUM","Inspect stock-message role and aria-live.","Accessible stock status updates.","Status announcement missing."),
 "JS_STOCK_GUARD_MISSING":("HIGH","Inspect local JS selected-stock guard.","Every selection recomputes preview disabled; checkout always disabled.","JS safety guard incomplete."),
 "EXTERNAL_IO_DETECTED":("CRITICAL","Inspect HTML for network or form elements.","No URLs, forms, requests or checkout actions.","External I/O surface present."),
 "IMAGE_SOURCE_UNSAFE":("HIGH","Inspect image source and local SVG.","Only repository-local original vector image.","Image source or SVG unsafe."),
 "SYNTHETIC_NOTICE_MISSING":("MEDIUM","Inspect main data-synthetic attribute and notice.","Clearly marked offline fictional demo.","Synthetic disclaimer absent."),
 "CSP_MISSING":("MEDIUM","Inspect content-security-policy meta.","No external default resource access.","Strict CSP missing."),
 "BUTTON_TYPE_INVALID":("HIGH","Inspect action button types.","Only type=button; never submit.","Unsafe button type.")
}
class InputHold(ValueError):
 def __init__(self,code):
  super().__init__(code);self.code=code
class Document(HTMLParser):
 def __init__(self):
  super().__init__(convert_charrefs=True)
  self.nodes=[];self.stack=[];self.texts={};self.scripts=[]
 def handle_starttag(self,tag,attrs):
  data=dict(attrs);self.nodes.append((tag,data))
  if tag not in VOID:self.stack.append((tag,data.get("id")))
 def handle_endtag(self,tag):
  for i in range(len(self.stack)-1,-1,-1):
   if self.stack[i][0]==tag:
    del self.stack[i:];return
 def handle_data(self,data):
  if any(t=="script" for t,_ in self.stack):self.scripts.append(data)
  for tag,ident in self.stack:
   if ident and tag!="script":self.texts.setdefault(ident,[]).append(data)
 def tags(self,name):return [a for t,a in self.nodes if t==name]
 def by_id(self,ident):
  found=[a for _,a in self.nodes if a.get("id")==ident]
  return found[0] if len(found)==1 else {}
 def text(self,ident):return " ".join(" ".join(self.texts.get(ident,[])).split())
def sha(raw):return hashlib.sha256(raw).hexdigest()

def analyze(html_raw,svg_raw):
 if len(html_raw)>80000 or len(svg_raw)>20000:raise InputHold("OVERSIZE_SYNTHETIC_ASSET")
 if b"\x00" in html_raw or b"\x00" in svg_raw:raise InputHold("BINARY_ASSET")
 try:html=html_raw.decode("utf-8-sig");svg=svg_raw.decode("utf-8-sig")
 except UnicodeError:raise InputHold("EXPECTED_UTF8") from None
 d=Document();d.feed(html);d.close()
 found=set()
 def issue(code,condition):
  if condition:found.add(code)
 issue("SYNTHETIC_NOTICE_MISSING",not(
  len(d.tags("main"))==1 and d.tags("main")[0].get("data-synthetic")=="true" and
  "Offline synthetic QA fixture" in html and "nothing is available to purchase" in html))
 csp=[x.get("content","") for x in d.tags("meta") if x.get("http-equiv","").casefold()=="content-security-policy"]
 issue("CSP_MISSING",not(len(csp)==1 and "default-src 'none'" in csp[0] and "form-action 'none'" in csp[0]))
 ban=(r"https?://|mailto:|fetch\s*\(|XMLHttpRequest|WebSocket|sendBeacon|window\.open|"
      r"document\.cookie|localStorage|sessionStorage|navigator\.|location\.href")
 issue("EXTERNAL_IO_DETECTED",bool(re.search(ban,html,re.I)) or
       any(tag in ("form","iframe","a","object","embed") for tag,_ in d.nodes) or
       any(x.get("src","").startswith(("http:","https:","//")) for x in d.tags("script")))
 images=d.tags("img");img=images[0] if len(images)==1 else {}
 issue("IMAGE_ALT_MISSING",not(isinstance(img.get("alt"),str) and len(img.get("alt","").strip())>=20))
 issue("IMAGE_RIGHTS_UNVERIFIED",img.get("data-image-rights")!="original-synthetic" or
       not img.get("data-image-license","").startswith("Mira Val original"))
 issue("IMAGE_SOURCE_UNSAFE",img.get("src")!="product-art.svg" or not(
       svg.lstrip().startswith("<?xml") and '<svg xmlns="http://www.w3.org/2000/svg"' in svg
       and "<title" in svg and "<desc" in svg and "href=" not in svg and "<script" not in svg))
 card=d.by_id("product-card")
 try:
  list_cents=int(card.get("data-list-cents",""));sale_cents=int(card.get("data-sale-cents",""))
  pct=int(card.get("data-discount-pct",""))
  good=(card.get("data-currency")=="USD" and 0<sale_cents<list_cents<=100000 and
        (list_cents-sale_cents)*100==list_cents*pct and
        d.text("list-price")=="$"+f"{list_cents//100}.{list_cents%100:02d}" and
        d.text("sale-price")=="$"+f"{sale_cents//100}.{sale_cents%100:02d}")
  issue("PRICE_VALUE_INVALID",not good)
  issue("DISCOUNT_INCONSISTENT",d.text("discount")!=f"{pct}% off")
 except (ValueError,TypeError):issue("PRICE_VALUE_INVALID",True)
 radios=[x for x in d.tags("input") if x.get("type")=="radio"]
 ids=[x.get("id") for x in radios];checked=[x for x in radios if "checked" in x]
 issue("KEYBOARD_SELECTION_INVALID",not(len(radios)==3 and len(set(ids))==3 and
       all(x.get("name")=="shade" and x.get("id","").startswith("shade-") and
       x.get("value") and x.get("tabindex") is None for x in radios) and
       len(checked)==1 and len(d.tags("fieldset"))==1 and len(d.tags("legend"))==1))
 labels=[x.get("for") for x in d.tags("label") if x.get("for")]
 issue("RADIO_LABEL_MISSING",any(ident not in labels for ident in ids))
 issue("STOCK_DATA_INVALID",any(not(isinstance(x.get("data-stock"),str) and
       re.fullmatch(r"(?:0|[1-9][0-9]*)",x.get("data-stock","")) and
       int(x["data-stock"])<=1000) for x in radios))
 selected=checked[0].get("data-stock") if len(checked)==1 else None
 preview=d.by_id("preview-btn");checkout=d.by_id("checkout-btn")
 issue("BUTTON_TYPE_INVALID",preview.get("type")!="button" or checkout.get("type")!="button")
 issue("OUT_OF_STOCK_PREVIEW_ENABLED",selected=="0" and "disabled" not in preview)
 issue("CHECKOUT_ENABLED","disabled" not in checkout or checkout.get("aria-disabled")!="true")
 status=d.by_id("stock-message")
 issue("STOCK_FEEDBACK_INACCESSIBLE",status.get("role")!="status" or
       status.get("aria-live")!="polite" or preview.get("aria-describedby")!="stock-message")
 script="\n".join(d.scripts)
 issue("KEYBOARD_SELECTION_INVALID",not('addEventListener("change", syncSelection)' in script and
       "syncSelection();" in script))
 issue("JS_STOCK_GUARD_MISSING",not(
       "Number.isInteger(stock) && stock > 0" in script and
       "previewButton.disabled = !available;" in script and
       script.count("checkoutButton.disabled = true;")>=2 and
       "if (previewButton.disabled) return;" in script) or
       "checkoutButton.addEventListener" in script)
 codes=sorted(found)
 result={"schema":VERSION,"status":"PASS" if not codes else "SYNTHETIC_BUGS",
         "issue_count":len(codes),"codes":codes,
         "html_sha256":sha(html_raw),"image_sha256":sha(svg_raw),
         "input_synthetic_only":True,"browser_keyboard_events_executed":False,
         "real_store_tested":False,"checkout_performed":False,
         "external_requests_made":False,"buyer_contract_verified":False,
         "funding_verified":False}
 return codes,result

def issues_csv(codes):
 out=io.StringIO(newline="");writer=csv.writer(out,lineterminator="\n")
 writer.writerow(("bug_id","severity","issue_code","reproduction_steps","expected","synthetic_observed"))
 for number,code in enumerate(sorted(set(codes)),1):
  severity,steps,expected,observed=BUGS[code]
  writer.writerow((f"BUG-C05-{number:03}",severity,code,steps,expected,observed))
 return out.getvalue().encode()

def atomic(path,data):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(prefix=".c05-",dir=path.parent)
 try:
  with os.fdopen(fd,"wb") as stream:
   stream.write(data);stream.flush();os.fsync(stream.fileno())
  os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)

def run(source,image,out):
 if source.is_symlink() or image.is_symlink() or source.suffix.lower()!=".html" or \
    image.name!="product-art.svg" or not source.is_file() or not image.is_file():
  raise InputHold("REGULAR_SYNTHETIC_FILES_REQUIRED")
 if out.is_symlink() or (out.exists() and not out.is_dir()):
  raise InputHold("UNSAFE_OUTPUT_DIRECTORY")
 if any((out/name).resolve() in (source.resolve(),image.resolve())
        for name in ("bugs.csv","summary.json")):raise InputHold("OUTPUT_OVERLAPS_INPUT")
 codes,summary=analyze(source.read_bytes(),image.read_bytes())
 raw=issues_csv(codes);summary["bugs_csv_sha256"]=sha(raw)
 atomic(out/"bugs.csv",raw)
 atomic(out/"summary.json",(json.dumps(summary,indent=2,sort_keys=True)+"\n").encode())
 return summary

def main(argv=None):
 p=argparse.ArgumentParser(description="Offline static QA of original synthetic product-card HTML")
 p.add_argument("html",type=Path);p.add_argument("--out",type=Path,required=True)
 args=p.parse_args(argv)
 try:r=run(args.html,args.html.parent/"product-art.svg",args.out)
 except InputHold as exc:
  print(json.dumps({"status":"HOLD","reason_code":exc.code},sort_keys=True));return 2
 except (OSError,ValueError):
  print(json.dumps({"status":"HOLD","reason_code":"INVALID_LOCAL_INPUT"},sort_keys=True));return 2
 print(json.dumps({"status":r["status"],"issue_count":r["issue_count"],"codes":r["codes"],
                   "browser_run":False,"real_store_tested":False,"checkout_performed":False},sort_keys=True))
 return 0 if not r["issue_count"] else 1
if __name__=="__main__":sys.exit(main())
