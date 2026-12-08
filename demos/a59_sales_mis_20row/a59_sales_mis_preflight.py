#!/usr/bin/env python3
"""Mira Val A59: bounded, fail-closed sales MIS CSV preflight (Python 3.12 stdlib).

20 ROW SYNTHETIC ONLY, no customer content. One CSV input, fixed schema.
No inferred contact changes, dedupe deletion, or currency conversion.
If ANY ambiguity: HOLD, row-level JSON diff only, NO clean master.
Never rewrites the input. Outputs are create-only.
"""
from __future__ import annotations
import argparse,csv,datetime,decimal,hashlib,io,json,re,sys
from pathlib import Path
from collections import Counter

OWNER="bd7be40558bb1ac39952002bd4a0468e3c9ce243a1bf5586d1ddd50e6684b72a"
FIELDS=("sale_id","sale_date","region","product","amount","currency")
MAX_ROWS=25
MAX_BYTES=24000
HEXDATE=re.compile(r"^\d{4}-\d{2}-\d{2}$")
DOTDATE=re.compile(r"^(\d{2})\.(\d{2})\.(\d{4})$")
SLASHDATE=re.compile(r"^(\d{2})/(\d{2})/(\d{4})$")
ID=re.compile(r"^[A-Z][0-9]{3}$")
WORD=re.compile(r"^[A-Za-z][A-Za-z 0-9_-]{0,40}$")
USD=re.compile(r"^(?:[0-9]+|[1-9][0-9]{0,2}(?:,[0-9]{3})+)\.[0-9]{2}$")
EUR=re.compile(r"^(?:[0-9]+|[1-9][0-9]{0,2}(?:\.[0-9]{3})+),[0-9]{2}$")
AMBIG=re.compile(r"^[0-9]{1,3}[.,][0-9]{3}$")

def sha(raw:bytes)->str:return hashlib.sha256(raw).hexdigest()

def date(value):
    if HEXDATE.fullmatch(value):
        try:return datetime.date.fromisoformat(value).isoformat(),None
        except ValueError:return None,"INVALID_DATE"
    m=DOTDATE.fullmatch(value)
    if m:
        day,month,year=map(int,m.groups())
        try:return datetime.date(year,month,day).isoformat(),None
        except ValueError:return None,"INVALID_DATE"
    m=SLASHDATE.fullmatch(value)
    if m:
        a,b,year=map(int,m.groups())
        if a<=12 and b<=12 and a!=b:return None,"AMBIGUOUS_DAY_MONTH"
        if a>12 and b>12:return None,"INVALID_DATE"
        day,month=(a,b) if a>12 or a==b else (b,a)
        try:return datetime.date(year,month,day).isoformat(),None
        except ValueError:return None,"INVALID_DATE"
    return None,"UNSUPPORTED_DATE_FORMAT"

def amount(value,currency):
    if value.startswith("-"):return None,"NEGATIVE_SALE_NEEDS_REFUND_POLICY"
    if AMBIG.fullmatch(value):return None,"AMBIGUOUS_THOUSANDS_OR_DECIMAL"
    if currency not in ("USD","EUR"):return None,"UNAPPROVED_CURRENCY"
    ok=USD.fullmatch(value) if currency=="USD" else EUR.fullmatch(value)
    if not ok:return None,"INVALID_OR_AMBIGUOUS_AMOUNT_FORMAT"
    candidate=(value.replace(",","") if currency=="USD"
               else value.replace(".","").replace(",","."))
    try:
        n=decimal.Decimal(candidate)
        if not n.is_finite() or n<0:return None,"NEGATIVE_OR_NONFINITE"
        if n>10000000:return None,"AMOUNT_OVER_DEMO_LIMIT"
        return format(n.quantize(decimal.Decimal(".01")),".2f"),None
    except decimal.InvalidOperation:return None,"AMOUNT_DECIMAL_INVALID"

def load(data:bytes):
    if not 1<=len(data)<=MAX_BYTES or b"\0" in data:raise ValueError("HOLD_INPUT_SIZE_OR_NULL")
    try:
        text=data.decode("utf-8-sig")
        rd=csv.reader(io.StringIO(text,newline=""),strict=True)
        head=next(rd)
        if tuple(head)!=FIELDS:raise ValueError("HOLD_HEADER_SCHEMA_DRIFT_OR_DUPLICATE")
        rows=list(rd)
    except (UnicodeError,csv.Error,StopIteration) as e:
        raise ValueError("HOLD_CSV_DECODE_OR_STRUCTURE") from e
    if not 1<=len(rows)<=MAX_ROWS:raise ValueError("HOLD_ROW_COUNT")
    if any(len(row)!=len(FIELDS) for row in rows):raise ValueError("HOLD_COLUMN_COUNT")
    return [dict(zip(FIELDS,row)) for row in rows]

def inspect(data:bytes):
    rows=load(data)
    ids=Counter(x["sale_id"].strip() for x in rows)
    checks=[]
    for i,raw in enumerate(rows,start=2):
        issues=[];normalized={};changed=[]
        sid=raw["sale_id"].strip()
        if not ID.fullmatch(sid):issues.append("INVALID_SALE_ID")
        if ids[sid]>1:issues.append("DUPLICATE_SALE_ID_NO_AUTO_DEDUP")
        normalized["sale_id"]=sid
        dt,err=date(raw["sale_date"].strip())
        if err:issues.append(err)
        else:normalized["sale_date"]=dt
        for key in ("region","product"):
            value=raw[key].strip()
            if not WORD.fullmatch(value):issues.append("INVALID_OR_BLANK_"+key.upper())
            else:normalized[key]=value
        currency=raw["currency"].strip()
        if currency not in ("USD","EUR"):issues.append("UNAPPROVED_CURRENCY")
        normalized["currency"]=currency
        money,err=amount(raw["amount"].strip(),currency)
        if err:issues.append(err)
        else:normalized["amount"]=money
        issues=list(dict.fromkeys(issues))
        for key in FIELDS:
            proposed=normalized.get(key)
            if proposed is not None and proposed!=raw[key]:
                changed.append({"field":key,"before":raw[key],"proposed":proposed})
        checks.append({
            "source_line":i,"sale_id_from_source":raw["sale_id"],
            "status":"HOLD" if issues else "PASS",
            "issues":issues,"proposed_changes":changed,
            "original":raw,"normalized_if_unambiguous":normalized if not issues else None
        })
    holds=[row for row in checks if row["status"]=="HOLD"]
    result={
      "schema":"mira.a59.synthetic_sales_mis_preflight.v1",
      "source_owner_sha256":OWNER,
      "original_sha256":sha(data),"original_rows":len(rows),
      "passed_rows":len(rows)-len(holds),"held_rows":len(holds),
      "status":"HOLD_REVIEW_REQUIRED" if holds else "PASS_CLEAN_MASTER_ALLOWED",
      "no_clean_master_on_any_hold":True,
      "does_not_convert_currency":True,
      "does_not_drop_duplicate_keys":True,
      "client_work_proven":False,"funded_order_proven":False,
      "row_checks":checks
    }
    return result

def render_csv(rows):
    f=io.StringIO(newline="")
    writer=csv.DictWriter(f,fieldnames=FIELDS,lineterminator="\n")
    writer.writeheader()
    for row in rows:writer.writerow(row)
    return f.getvalue().encode("utf-8")

def output(input_file:Path,out_dir:Path):
    if out_dir.exists():raise FileExistsError("HOLD_OUTPUT_ALREADY_EXISTS")
    data=input_file.read_bytes()
    report=inspect(data)
    if input_file.read_bytes()!=data:raise ValueError("HOLD_SOURCE_CHANGED")
    out_dir.mkdir(parents=False,exist_ok=False)
    report_blob=(json.dumps(report,indent=2,sort_keys=True,ensure_ascii=False)+"\n").encode()
    (out_dir/"row_level_diff.json").write_bytes(report_blob)
    if report["status"]=="PASS_CLEAN_MASTER_ALLOWED":
        clean=[check["normalized_if_unambiguous"] for check in report["row_checks"]]
        (out_dir/"clean_master.csv").write_bytes(render_csv(clean))
    return report

def cli():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    try:
        r=output(a.input,a.out)
    except (OSError,ValueError,csv.Error) as e:
        print("HOLD_INVALID_SOURCE: "+str(e)[:160],file=sys.stderr)
        return 2
    print("A59_ROWS="+str(r["original_rows"]))
    print("A59_PASS="+str(r["passed_rows"])+" HOLD="+str(r["held_rows"]))
    print("A59_ORIGINAL_SHA256="+r["original_sha256"])
    print("A59_RESULT="+r["status"])
    print("A59_OUT_DIFF_SHA256="+sha((a.out/"row_level_diff.json").read_bytes()))
    print("A59_MASTER_EMITTED="+str((a.out/"clean_master.csv").exists()))
    return 0 if r["status"]=="PASS_CLEAN_MASTER_ALLOWED" else 1

if __name__=="__main__":sys.exit(cli())
