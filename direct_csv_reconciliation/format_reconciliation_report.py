#!/usr/bin/env python3
"""Format an authorized local reconciliation JSON result; never reconcile or send."""
import argparse
import csv
import hashlib
import html
import io
import json
import os
from pathlib import Path
import re
import stat
import sys

MAX_BYTES=2*1024*1024
MAX_ROWS=10000
MAX_INTEGER=9007199254740991
ID=re.compile(r"[A-Za-z0-9_-]{1,60}\Z")
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}\Z")
SUM_KEYS=("input_events","accepted","duplicate","rejected","pending","orders","net_cents")
CATEGORIES=("accepted","duplicate","rejected","pending")
DIR_FLAGS=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC

class Invalid(ValueError): pass
def fail(message): raise Invalid(message)
def exact(obj,keys,label):
    if not isinstance(obj,dict) or set(obj)!=set(keys):fail(label+" schema")
    return obj
def pairs(items):
    result={}
    for k,v in items:
        if k in result:fail("duplicate JSON field")
        result[k]=v
    return result
def nonfinite(_):fail("nonfinite JSON value")
def integer(value,label,maximum=MAX_INTEGER):
    if type(value) is not int or not 0<=value<=maximum:fail(label+" integer range")
    return value
def ident(value,label):
    if not isinstance(value,str) or not ID.fullmatch(value):fail(label+" identifier")
    return value
def rows(value,label):
    if not isinstance(value,list) or len(value)>MAX_ROWS:fail(label+" list size")
    return value
def basename(value,suffix=None):
    if not isinstance(value,str) or not NAME.fullmatch(value) or (suffix and not value.endswith(suffix)):
        fail("local basename required")
    return value
def sig(st):return st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns
def read(rootfd,name):
    name=basename(name,".json")
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=rootfd)
    try:
        before=os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_uid!=os.geteuid() or not 0<before.st_size<=MAX_BYTES:
            fail("input type/owner/size")
        data=bytearray()
        while len(data)<=MAX_BYTES:
            part=os.read(fd,min(65536,MAX_BYTES+1-len(data)))
            if not part:break
            data.extend(part)
        after=os.fstat(fd)
        named=os.stat(name,dir_fd=rootfd,follow_symlinks=False)
        if len(data)!=before.st_size or sig(before)!=sig(after) or sig(after)!=sig(named):
            fail("input changed")
    finally:os.close(fd)
    return bytes(data)
def normalize(raw):
    obj=json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=nonfinite)
    top=exact(obj,("summary","orders","accepted","duplicate","rejected","pending"),"result")
    s=exact(top["summary"],SUM_KEYS,"summary")
    summary={k:integer(s[k],"summary."+k) for k in SUM_KEYS}
    if summary["input_events"]>MAX_ROWS:fail("input event limit")
    if summary["input_events"]!=sum(summary[k] for k in CATEGORIES):fail("event count mismatch")
    orders=[];seen_orders=set()
    for row in rows(top["orders"],"orders"):
        row=exact(row,("order_id","sale_cents","refunded_cents"),"order")
        oid=ident(row["order_id"],"order")
        sale=integer(row["sale_cents"],"sale")
        refund=integer(row["refunded_cents"],"refund")
        if oid in seen_orders or sale==0 or refund>sale:fail("order balance or duplicate identifier")
        seen_orders.add(oid)
        orders.append({"order_id":oid,"sale_cents":sale,"refunded_cents":refund,
                       "net_cents":sale-refund})
    if len(orders)!=summary["orders"] or sum(r["net_cents"] for r in orders)!=summary["net_cents"]:
        fail("order count/net mismatch")
    audit=[];seen_index=set()
    accepted_codes={"SALE_RECORDED","REFUND_RECORDED","PENDING_REFUND_SETTLED"}
    rejected_codes={"INVALID_EVENT","EVENT_ID_CONTENT_CONFLICT_HOLD","MULTIPLE_SALES_PER_ORDER",
                    "NET_CENTS_OVERFLOW_HOLD","REFUND_EXCEEDS_SALE"}
    for category in CATEGORIES:
        bucket=rows(top[category],category)
        if len(bucket)!=summary[category]:fail("category count mismatch")
        for row in bucket:
            if category=="accepted":
                exact(row,("index","event_id","status"),"accepted")
                code=row["status"]
                if not isinstance(code,str) or code not in accepted_codes:fail("accepted status")
            elif category=="duplicate":
                exact(row,("index","event_id"),"duplicate")
                code=""
            elif category=="pending":
                exact(row,("index","event_id","reason"),"pending")
                code=row["reason"]
                if code!="WAITING_FOR_SALE":fail("pending reason")
            else:
                if not isinstance(row,dict):fail("rejected row")
                code=row.get("reason")
                if not isinstance(code,str) or code not in rejected_codes:fail("rejected reason")
                exact(row,("index","reason") if code=="INVALID_EVENT" else ("index","event_id","reason"),"rejected")
            idx=integer(row["index"],"event index",MAX_ROWS)
            if idx>=summary["input_events"] or idx in seen_index:fail("event index coverage")
            seen_index.add(idx)
            event_id=ident(row["event_id"],"event") if "event_id" in row else ""
            audit.append({"index":idx,"category":category,"event_id":event_id,"recorded_status_or_reason":code})
    if seen_index!=set(range(summary["input_events"])):fail("missing event index")
    return summary,orders,sorted(audit,key=lambda r:r["index"])
def esc(value):return html.escape(str(value),quote=True)
def table(headers,data):
    return ("<div class=\"scroll\"><table><thead><tr>"+
            "".join("<th scope=\"col\">"+esc(h)+"</th>" for h in headers)+
            "</tr></thead><tbody>"+
            "".join("<tr>"+"".join("<td>"+esc(c)+"</td>" for c in row)+"</tr>" for row in data)+
            "</tbody></table></div>")
def render(summary,orders,audit,kind,source_sha):
    synthetic=kind=="synthetic-public-demo"
    title="Synthetic public reconciliation demonstration" if synthetic else "Local reconciliation result"
    boundary=("Historical public synthetic demo output; no customer, payment or live system."
              if synthetic else "Authorized local result presentation; client and live status not established.")
    labels={"input_events":"Input events","accepted":"Accepted events","duplicate":"Duplicate events",
            "rejected":"Rejected events","pending":"Pending events","orders":"Orders",
            "net_cents":"Net cents"}
    cards="".join("<div class=\"metric\"><span>"+esc(labels[k])+"</span><strong>"+esc(summary[k])+"</strong></div>"
                  for k in SUM_KEYS)
    order_table=table(("Order","Recorded sale (cents)","Recorded refunds (cents)","Derived net (cents)"),
                      [(r["order_id"],r["sale_cents"],r["refunded_cents"],r["net_cents"]) for r in orders])
    audit_table=table(("Input index","Category","Event ID","Recorded status / reason"),
                      [(r["index"],r["category"],r["event_id"] or "—",r["recorded_status_or_reason"] or "—") for r in audit])
    return ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            "<title>Mira Val | "+esc(title)+"</title>"
            "<style>body{margin:0;background:#f4f7f9;color:#142938;font:16px/1.5 system-ui,sans-serif}"
            "main{max-width:1020px;margin:auto;padding:28px 20px} header{border-bottom:1px solid #d5e0e5;"
            "padding-bottom:18px} h1{font-size:clamp(1.7rem,4vw,2.4rem);line-height:1.15;margin:.3rem 0}"
            ".brand{font-size:.85rem;font-weight:700;letter-spacing:.11em;color:#17675d}"
            ".notice{padding:14px;background:#fff2ce;border-left:4px solid #ba8108}.grid{display:grid;"
            "grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px}"
            ".metric{background:white;border:1px solid #d5e0e5;border-radius:8px;padding:12px}"
            ".metric span{display:block;color:#354b59;font-size:.85rem}.metric strong{font-size:1.5rem}"
            ".scroll{overflow-x:auto;background:#fff;border:1px solid #d5e0e5;border-radius:8px}"
            "table{border-collapse:collapse;width:100%;text-align:left}th,td{padding:10px 12px;"
            "border-bottom:1px solid #e3eaee}th{background:#e5efee}td{overflow-wrap:anywhere;vertical-align:top}"
            "code{overflow-wrap:anywhere}footer{margin-top:24px;color:#425965;font-size:.9rem}</style></head>"
            "<body><main><header><div class=\"brand\">MIRA VAL · DIRECT OFFLINE</div><h1>"+esc(title)+"</h1>"
            "<p class=\"notice\">"+esc(boundary)+" No new reconciliation or independent input-event verification "
            "was performed by this formatter. Currency is not specified; amounts are integer cents.</p></header>"
            "<h2>Observed summary</h2><section class=\"grid\">"+cards+"</section>"
            "<h2>Order balances</h2><p>Net per order is derived as recorded sale minus recorded refunds.</p>"+
            order_table+"<h2>Input-event audit</h2><p>Ordered by zero-based input index; no original event values invented.</p>"+
            audit_table+"<footer>Source result SHA-256: <code>"+esc(source_sha)+"</code><br>"
            "Presentation only. No claim of client acceptance, funding, live integration or production readiness."
            "</footer></main></body></html>\n").encode("utf-8")
def spreadsheet_text(value):
    # CSV text fields may be interpreted as spreadsheet formulae; keep raw
    # identifiers in HTML/source JSON and neutralize formula-prefix text only.
    if value and value[0] in "=+-@ \t\r\n":return "'"+value
    return value
def csv_bytes(headers,data):
    stream=io.StringIO(newline="")
    writer=csv.writer(stream,lineterminator="\n")
    writer.writerow(headers);writer.writerows(data)
    return stream.getvalue().encode("utf-8")
def json_bytes(obj):
    return (json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
def put(fd,name,data):
    out=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=fd)
    with os.fdopen(out,"wb") as file:
        file.write(data);file.flush();os.fsync(file.fileno())
def publish(rootfd,name,files):
    name=basename(name)
    os.mkdir(name,0o700,dir_fd=rootfd)
    fd=os.open(name,DIR_FLAGS,dir_fd=rootfd)
    try:
        before=os.fstat(fd)
        if before.st_uid!=os.geteuid() or stat.S_IMODE(before.st_mode)!=0o700:fail("output privacy")
        for filename,data in files.items():put(fd,filename,data)
        os.fsync(fd)
        named=os.stat(name,dir_fd=rootfd,follow_symlinks=False)
        if (before.st_dev,before.st_ino)!=(named.st_dev,named.st_ino):fail("output moved")
        os.fsync(rootfd)
    finally:os.close(fd)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",required=True,help="authorized JSON basename beside this source")
    parser.add_argument("--out",required=True,help="fresh output directory basename")
    parser.add_argument("--kind",required=True,choices=("synthetic-public-demo","local-unverified"))
    args=parser.parse_args()
    rootfd=os.open(str(Path(__file__).absolute().parent),DIR_FLAGS)
    try:
        owner=os.fstat(rootfd)
        if owner.st_uid!=os.geteuid() or (stat.S_IMODE(owner.st_mode)&0o077):fail("private owner directory required")
        data=read(rootfd,args.input)
        source_sha=hashlib.sha256(data).hexdigest()
        summary,orders,audit=normalize(data)
        files={
            "reconciliation-report.html":render(summary,orders,audit,args.kind,source_sha),
            "summary.csv":csv_bytes(("metric","value"),[(k,summary[k]) for k in SUM_KEYS]),
            "orders.csv":csv_bytes(("order_id","sale_cents","refunded_cents","derived_net_cents"),
                [(spreadsheet_text(r["order_id"]),r["sale_cents"],r["refunded_cents"],r["net_cents"]) for r in orders]),
            "event-audit.csv":csv_bytes(("index","category","event_id","recorded_status_or_reason"),
                [(r["index"],r["category"],spreadsheet_text(r["event_id"]),
                  spreadsheet_text(r["recorded_status_or_reason"])) for r in audit]),
            "source-result.json":data
        }
        manifest={"schema":"mira.reconciliation-presentation.v1","kind":args.kind,
                  "source_result_sha256":source_sha,"source_summary":summary,
                  "money_unit":"integer cents, currency not specified",
                  "derived_fields":["orders.derived_net_cents"],
                  "csv_text_formula_prefixes_neutralized":True,
                  "rendered_only":True,"new_reconciliation_performed":False,
                  "client_acceptance_verified":False,"funding_verified":False,
                  "live_integration_verified":False,"production_ready":False,
                  "files":{name:{"bytes":len(content),"sha256":hashlib.sha256(content).hexdigest()}
                           for name,content in files.items()}}
        files["COMPLETE.json"]=json_bytes(manifest)
        publish(rootfd,args.out,files)
        print("PRESENTATION_WRITTEN; NO_NEW_RECONCILIATION")
        return 0
    except (OSError,ValueError,UnicodeError,RecursionError) as error:
        print("HOLD "+(str(error) if isinstance(error,Invalid) else type(error).__name__),file=sys.stderr)
        return 2
    finally:os.close(rootfd)
if __name__=="__main__":raise SystemExit(main())
