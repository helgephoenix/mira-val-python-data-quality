"""Synthetic-first invoice CSV reconciliation pilot.
Validation-only: never alters an input file or silently corrects a financial record.
Python 3.12+ standard library; no API, model, payment or remote service.
"""
from __future__ import annotations
import argparse
import csv
import datetime as dt
import decimal
import hashlib
import io
import json
import os
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path
REQUIRED=("invoice_id","invoice_date","currency","subtotal","tax","total")
VERSION="0.1.0"
NUM=re.compile(r"^(0|[1-9][0-9]*)(?:\.([0-9]{1,2}))?$")
CUR=re.compile(r"^[A-Z]{3}$")
ISO_DATE=re.compile(r"^\d{4}-\d{2}-\d{2}$")
CENTS=decimal.Decimal("0.01")
class ScopeError(ValueError):pass
def hash_bytes(raw:bytes):return hashlib.sha256(raw).hexdigest()
def atomic_bytes(path:Path,data:bytes):
 path.parent.mkdir(parents=True,exist_ok=True)
 fd,tmp=tempfile.mkstemp(prefix=".invoice-",dir=str(path.parent))
 try:
  with os.fdopen(fd,"wb") as w:w.write(data);w.flush();os.fsync(w.fileno())
  os.replace(tmp,path)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def amount(text):
 t=str(text).strip()
 if not NUM.fullmatch(t):return None
 try:
  value=decimal.Decimal(t)
  if not value.is_finite() or value<0:return None
  return value.quantize(CENTS)
 except decimal.DecimalException:return None
def check_date(value):
 s=str(value).strip()
 if not ISO_DATE.fullmatch(s):return False
 try:dt.date.fromisoformat(s);return True
 except ValueError:return False
def analyze(raw:bytes,max_rows=500,max_cols=20):
 if len(raw)>1024*1024:raise ScopeError("input_file_exceeds_one_megabyte")
 try:text=raw.decode("utf-8-sig")
 except UnicodeDecodeError:raise ScopeError("expected_utf8_csv") from None
 reader=csv.DictReader(io.StringIO(text,newline=""))
 headers=reader.fieldnames
 if not headers:raise ScopeError("empty_or_missing_header")
 if len(headers)>max_cols:raise ScopeError("too_many_columns")
 if len(set(headers))!=len(headers) or not set(REQUIRED).issubset(set(headers)):
  raise ScopeError("required_or_unique_headers_missing")
 issues=[];seen=set();casefold_seen={};rows=0
 for row in reader:
  rows+=1
  if rows>max_rows:raise ScopeError("too_many_rows")
  n=rows+1 # CSV heading is line 1; input with multiline cells outside $29 scope.
  if None in row:raise ScopeError("rows_have_extra_columns")
  if any(k not in row or row[k] is None for k in REQUIRED):
   issues.append((n,"missing_required_field"));continue
  invoice=str(row["invoice_id"]).strip()
  if not invoice:issues.append((n,"missing_invoice_id"))
  elif invoice in seen:issues.append((n,"duplicate_invoice_id"))
  else:
   # Same spelling under Unicode casefold may collide in a downstream importer.
   # This is review-only: case-sensitive invoice IDs can legitimately differ.
   fold=invoice.casefold()
   earlier=casefold_seen.get(fold)
   if earlier is not None and earlier!=invoice:
    issues.append((n,"invoice_id_casefold_collision_review"))
   else:casefold_seen.setdefault(fold,invoice)
   seen.add(invoice)
  if not check_date(row["invoice_date"]):issues.append((n,"invalid_invoice_date"))
  if not CUR.fullmatch(str(row["currency"]).strip()):
   issues.append((n,"invalid_currency_code"))
  amounts=[amount(row[k]) for k in ("subtotal","tax","total")]
  for key,val in zip(("subtotal","tax","total"),amounts):
   if val is None:issues.append((n,"invalid_"+key))
  if all(v is not None for v in amounts):
   if amounts[0]+amounts[1]!=amounts[2]:issues.append((n,"subtotal_tax_total_mismatch"))
 return rows,issues
def report(raw:bytes,max_rows=500,max_cols=20):
 rows,issues=analyze(raw,max_rows=max_rows,max_cols=max_cols)
 codes=Counter(code for _,code in issues)
 output=io.StringIO(newline="")
 writer=csv.writer(output,lineterminator="\n")
 writer.writerow(("row_number","issue_code"))
 writer.writerows(issues)
 issues_csv=output.getvalue().encode("utf-8")
 summary={
  "schema":"mira.invoice_csv.reconciliation.validation.v1",
  "version":VERSION,
  "generated_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
  "source_sha256":hash_bytes(raw),"input_rows":rows,"issues_count":len(issues),
  "issue_code_counts":dict(sorted(codes.items())),
  "issues_csv_sha256":hash_bytes(issues_csv),
  "raw_invoice_values_in_report":False,
  "client_contract_verified":False,"client_data_used":False,
  "note":"Validation-only. No OCR, no automatic correction or financial assurance."
 }
 return issues_csv,summary
def execute(src:Path,out:Path,max_rows=500,max_cols=20):
 if not src.is_file():raise ScopeError("input_not_a_file")
 if src.resolve()==(out/"issues.csv").resolve() or src.resolve()==(out/"summary.json").resolve():
  raise ScopeError("input_output_collision")
 raw=src.read_bytes()
 issues_csv,summary=report(raw,max_rows=max_rows,max_cols=max_cols)
 atomic_bytes(out/"issues.csv",issues_csv)
 summary_bytes=(json.dumps(summary,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode("utf-8")
 atomic_bytes(out/"summary.json",summary_bytes)
 return summary
def main(argv=None):
 p=argparse.ArgumentParser(description="Offline invoice CSV validation (never changes source)")
 p.add_argument("source",type=Path);p.add_argument("--out",type=Path,required=True)
 p.add_argument("--max-rows",type=int,default=500)
 p.add_argument("--max-cols",type=int,default=20)
 a=p.parse_args(argv)
 try:
  if a.max_rows<1 or a.max_rows>500 or a.max_cols<6 or a.max_cols>20:
   raise ScopeError("unsupported_quote_limit")
  s=execute(a.source,a.out,a.max_rows,a.max_cols)
  print(json.dumps({"input_rows":s["input_rows"],"issues_count":s["issues_count"],
    "source_sha256":s["source_sha256"],"status":"REVIEW_REQUIRED" if s["issues_count"] else "NO_ISSUES_FOUND"},
    sort_keys=True))
  return 1 if s["issues_count"] else 0
 except (ScopeError,OSError,csv.Error) as e:
  print(json.dumps({"status":"HOLD","reason":str(e)[:150]}))
  return 2
if __name__=="__main__":sys.exit(main())
