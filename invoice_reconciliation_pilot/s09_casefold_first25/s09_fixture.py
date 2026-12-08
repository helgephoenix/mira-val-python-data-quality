"""Mira Val S09: reproducible 25-row fictional invoice ID collision acceptance pack.

A casefold match is a possible downstream key collision, not proof of duplicate invoices.
Synthetic-only rule: trim ASCII SP/TAB at invoice_id edges if the entire folded
key group contains exactly one row. HOLD both rows of every ambiguous key group.
Never casefold or merge actual stored IDs. Never alter original CSV. No paid API.
"""
from __future__ import annotations

import argparse
import collections
import csv
import hashlib
import io
import json
import os
import re
import sys
from pathlib import Path

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent
sys.path.insert(0,str(PARENT))
sys.path.insert(0,str(HERE))
import invoice_reconcile as improved
import baseline_invoice_reconcile as baseline

JOB="4253ccb4cd041350d3b7d3df33ab164391e4c7e87e5326385c9f6b553fc40dd9"
PUBLISHED_GIT_BLOB="2cc60ce96f43fd8e0d285547f315e8091bd9ac1c"
PUBLISHED_SHA="39a4e5da0b81920d7d9239ddacbfbd89e8e284c0129ceefc6bec79dcf3a107c6"
IMPROVED_SHA="a82bc6aba8f5e9dd4252fe1576a7dec2964f70182a8ee8c94bbaf2e751e6b059"
FIELDNAMES=list(baseline.REQUIRED)
INPUT_NAME="s09_original_25.csv"
DELIVERY_NAMES=[
 INPUT_NAME,"s09_original_byte_copy.csv","s09_candidate_25.csv",
 "s09_row_decisions_25.csv","s09_baseline_issues.csv",
 "s09_guarded_issues.csv","s09_candidate_issues.csv","s09_acceptance.json",
]
AUDIT_FIELDS=[
 "row_number","decision","rule","original_row_sha256","candidate_row_sha256",
 "invoice_id_before_sha256","invoice_id_after_sha256",
 "baseline_issue_count","guarded_issue_count","held_for_ambiguous_id"
]
class Hold(ValueError): pass
def sha(x:bytes)->str:return hashlib.sha256(x).hexdigest()
def blob(x:bytes)->str:return hashlib.sha1(b"blob "+str(len(x)).encode("ascii")+b"\0"+x).hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode()
def source_guard():
    base=(HERE/"baseline_invoice_reconcile.py").read_bytes()
    cand=(PARENT/"invoice_reconcile.py").read_bytes()
    if blob(base)!=PUBLISHED_GIT_BLOB or sha(base)!=PUBLISHED_SHA:
        raise Hold("HOLD_BASELINE_SOURCE_DRIFT")
    if sha(cand)!=IMPROVED_SHA:
        raise Hold("HOLD_IMPROVED_SOURCE_DRIFT")
    if baseline.REQUIRED!=improved.REQUIRED or len(FIELDNAMES)!=6:
        raise Hold("HOLD_SCOPE_SCHEMA_DRIFT")
    return {"baseline_git_blob_sha1":blob(base),"baseline_sha256":sha(base),
            "improved_sha256":sha(cand)}
def fixture_ids():
    # Entire set deliberately fictional and designed to exercise both exact and
    # potential case-insensitive collisions. Source records never contain PII.
    ids=[f"FICT-{i:03d}" for i in range(1,26)]
    overrides={
      2:" FICT-002 ",4:"FICT-004",5:"fict-004",
      7:"FICT-007  ",8:"  FICT-008",10:"FICT-010",11:"fict-010",
      12:" FICT-012",13:"FICT-007",15:" FICT-015 ",
      18:" FICT-018 ",19:"FICT-019",20:"fict-019",24:" FICT-024 "
    }
    for i,ident in overrides.items():ids[i-1]=ident
    return ids
def fixture():
    rows=[]
    for i,ident in enumerate(fixture_ids(),start=1):
        a=10000+113*i
        tax=19+i*7
        rows.append({
            "invoice_id":ident,
            "invoice_date":f"2026-12-{i:02d}",
            "currency":"EUR" if i%2 else "USD",
            "subtotal":f"{a//100}.{a%100:02d}",
            "tax":f"{tax//100}.{tax%100:02d}",
            "total":f"{(a+tax)//100}.{(a+tax)%100:02d}"})
    return rows
def csv_bytes(rows,headers):
    buffer=io.StringIO(newline="")
    writer=csv.DictWriter(buffer,fieldnames=headers,lineterminator="\n",
                          extrasaction="raise")
    writer.writeheader()
    for row in rows:writer.writerow(row)
    return buffer.getvalue().encode("utf-8")
def issue_bytes(items):
    return csv_bytes([{"row_number":str(n),"issue_code":c} for n,c in items],
                     ["row_number","issue_code"])
def input_guard(raw):
    if len(raw)>1024*1024 or b"\0" in raw:raise Hold("HOLD_INPUT_BINARY_OR_SIZE")
    try:text=raw.decode("utf-8")
    except UnicodeError:raise Hold("HOLD_NOT_UTF8") from None
    if text.count("\n")!=26 or "\r" in text:raise Hold("HOLD_MULTILINE_OR_CRLF")
    reader=csv.DictReader(io.StringIO(text,newline=""),strict=True)
    if reader.fieldnames!=FIELDNAMES:raise Hold("HOLD_HEADER")
    rows=list(reader)
    if len(rows)!=25 or any(None in r or any(v is None for v in r.values()) for r in rows):
        raise Hold("HOLD_25_ROWS_AND_COLUMNS")
    for row in rows:
        ident=row["invoice_id"]
        # All input IDs must be fictional and non-executable; no client scope.
        if not re.fullmatch(r"(?i)[ \t]*FICT-[0-9]{3}[ \t]*",ident):
            raise Hold("HOLD_NONFICTIONAL_ID")
        for value in row.values():
            if any(c in value for c in "\r\n\0"):
                raise Hold("HOLD_MULTILINE_CELLS")
            if value.lstrip(" \t").startswith(("=","+","@")):
                raise Hold("HOLD_CSV_FORMULA")
    return rows
def audit(rows,raw):
    source_guard()
    input_guard(raw)
    if rows!=fixture():raise Hold("HOLD_NOT_EXACT_PUBLISHED_FICTIONAL_FIXTURE")
    before_n,before=baseline.analyze(raw)
    after_n,after=improved.analyze(raw)
    if before_n!=25 or after_n!=25:raise Hold("HOLD_INPUT_ROW_COUNT")
    # Collision comparison only; never modify a stored ID to lower/upper case.
    folded=collections.defaultdict(list)
    for index,row in enumerate(rows):
        folded[row["invoice_id"].strip(" \t").casefold()].append(index)
    ambiguous={idx for indexes in folded.values() if len(indexes)>1 for idx in indexes}
    new_rows=[]
    audits=[]
    counts=collections.Counter()
    before_codes=collections.Counter(n for n,code in before)
    after_codes=collections.Counter(n for n,code in after)
    for idx,prior in enumerate(rows):
        candidate=dict(prior)
        raw_id=prior["invoice_id"]
        stripped=raw_id.strip(" \t")
        if idx in ambiguous:
            decision="HOLD_AMBIGUOUS_KEY";rule="NO_CHANGE_CASEFOLD_OR_TRIM_COLLISION"
        elif raw_id!=stripped:
            if not re.fullmatch(r"(?i)FICT-[0-9]{3}",stripped):
                raise Hold("HOLD_INVALID_TRIM_RESULT")
            candidate["invoice_id"]=stripped
            decision="APPROVED_SYNTHETIC_ASCII_TRIM"
            rule="TRIM_ONLY_ASCII_SP_TAB_EDGES"
        else:
            decision="UNCHANGED";rule="NO_TRANSFORM"
        if idx in ambiguous and candidate!=prior:raise Hold("HOLD_MUTATED_AMBIGUOUS_ROW")
        counts[decision]+=1
        new_rows.append(candidate)
        audits.append({
          "row_number":str(idx+2),
          "decision":decision,"rule":rule,
          "original_row_sha256":sha(canonical(prior)),
          "candidate_row_sha256":sha(canonical(candidate)),
          "invoice_id_before_sha256":sha(raw_id.encode("utf-8")),
          "invoice_id_after_sha256":sha(candidate["invoice_id"].encode("utf-8")),
          "baseline_issue_count":str(before_codes[idx+2]),
          "guarded_issue_count":str(after_codes[idx+2]),
          "held_for_ambiguous_id":str(idx in ambiguous).lower()
        })
    candidate=csv_bytes(new_rows,FIELDNAMES)
    candidate_count,candidate_issues=improved.analyze(candidate)
    if candidate_count!=25:raise Hold("HOLD_AFTER_ROW_LOSS")
    assert len(before)==1 and len(after)==len(candidate_issues)==4
    assert {code for _,code in after}=={"duplicate_invoice_id","invoice_id_casefold_collision_review"}
    assert counts=={"HOLD_AMBIGUOUS_KEY":8,"APPROVED_SYNTHETIC_ASCII_TRIM":6,"UNCHANGED":11},counts
    assert sum(x["held_for_ambiguous_id"]=="true" for x in audits)==8
    summary={
        "schema":"mira.s09.invoice.id.casefold.first25.fictional.v1",
        "source_job_sha256":JOB,"published_baseline_blob_sha1":PUBLISHED_GIT_BLOB,
        "baseline_sha256":PUBLISHED_SHA,"improved_sha256":IMPROVED_SHA,
        "rows_original":25,"rows_candidate":25,"row_logs":25,
        "baseline_issues":len(before),"improved_issues":len(after),
        "candidate_issues":len(candidate_issues),
        "casefold_review_added":sum(code=="invoice_id_casefold_collision_review" for _,code in after),
        "hold_rows":counts["HOLD_AMBIGUOUS_KEY"],
        "trimmed_rows":counts["APPROVED_SYNTHETIC_ASCII_TRIM"],
        "unchanged_rows":counts["UNCHANGED"],
        "original_sha256":sha(raw),"candidate_sha256":sha(candidate),
        "scope":"fictional_25_rows_only",
        "synthetic_rule_approval_only":True,
        "buyer_approved_rule":False,"original_preserved":True,
        "casefold_is_review_not_true_duplicate":True,
        "no_invoice_merge_or_auto_case_change":True,
        "no_client_or_customer_data":True,
        "buyer_contacted":False,"order_funded":False,"provider_ack":False,
        "paid_api_calls":0,"unknown_replay":False,
        "offer":"USD29 CSV import rescue, or invoice CSV validation from USD49; final scope/payment must be agreed"
    }
    result={
       INPUT_NAME:raw,
       "s09_original_byte_copy.csv":raw,
       "s09_candidate_25.csv":candidate,
       "s09_row_decisions_25.csv":csv_bytes(audits,AUDIT_FIELDS),
       "s09_baseline_issues.csv":issue_bytes(before),
       "s09_guarded_issues.csv":issue_bytes(after),
       "s09_candidate_issues.csv":issue_bytes(candidate_issues),
       "s09_acceptance.json":(json.dumps(summary,indent=2,sort_keys=True)+"\n").encode()
    }
    return result,summary
def calculate():
    rows=fixture()
    return audit(rows,csv_bytes(rows,FIELDNAMES))
def manifest(entries):
    return {
       "schema":"mira.s09.sha256.file.manifest.v1",
       "source_job_sha256":JOB,
       "files":{name:{"sha256":sha(data),"bytes":len(data)}
                for name,data in sorted(entries.items())},
       "self_excluded_to_avoid_circular_hash":True
    }
def build():
    files,summary=calculate()
    paths={name:HERE/name for name in files}
    if any(p.exists() or p.is_symlink() for p in paths.values()):
        raise Hold("HOLD_DELIVERY_ALREADY_EXISTS_NO_REPLAY")
    for name,value in files.items():
        with paths[name].open("xb") as f:
            f.write(value);f.flush();os.fsync(f.fileno())
    index=HERE/"s09_manifest_sha256.json"
    with index.open("xb") as f:
        f.write((json.dumps(manifest(files),indent=2,sort_keys=True)+"\n").encode())
    print("S09_FICTIONAL_FIRST25_BUILT=PASS")
    print("ROWS=25 HELD=8 TRIMMED=6 UNCHANGED=11")
    print("BEFORE_ISSUES=1 AFTER_GUARD_ISSUES=4 CASEFOLD_REVIEWS=3")
    print("SOURCE_SHA256="+summary["original_sha256"])
    print("CANDIDATE_SHA256="+summary["candidate_sha256"])
    print("MANIFEST_SHA256="+sha(index.read_bytes()))
def verify():
    files,summary=calculate()
    for name,value in files.items():
        path=HERE/name
        if not path.is_file() or path.is_symlink() or path.read_bytes()!=value:
            raise Hold("HOLD_FILE_SOURCE_MISMATCH_"+name)
    current=json.loads((HERE/"s09_manifest_sha256.json").read_text("utf-8"))
    if current!=manifest(files):raise Hold("HOLD_MANIFEST_DRIFT")
    if (HERE/INPUT_NAME).read_bytes()!=(HERE/"s09_original_byte_copy.csv").read_bytes():
        raise Hold("HOLD_ORIGINAL_CHANGED")
    print("S09_FICTIONAL_FIRST25_VERIFY=PASS")
    print("ROWS=25 HOLD=8 APPROVED_SYNTHETIC_TRIM=6 UNCHANGED=11")
    print("BASELINE_ISSUES=1 IMPROVED_ISSUES=4")
    print("ORIGINAL_SHA256="+summary["original_sha256"])
    print("CANDIDATE_SHA256="+summary["candidate_sha256"])
    print("SOURCE_JOB_SHA256="+JOB)
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("action",choices=("build","verify"))
    args=parser.parse_args()
    if args.action=="build":build()
    else:verify()
if __name__=="__main__":
    try:main()
    except (Hold,OSError,AssertionError) as e:
        print("S09_HOLD="+type(e).__name__+":"+str(e)[:160])
        raise SystemExit(2)
