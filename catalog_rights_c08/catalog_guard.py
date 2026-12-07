"""C08 offline synthetic product-catalog QA: stdlib only.

Zero network, no buyer data, no actual image licenses validated.
Ten strictly fictional products. Holds duplicate SKUs, forbidden image reuse,
missing demo art assertion and invalid prices before any simulated import.
Produces one clearly non-publishable HTML listing card with original inline SVG.
"""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict, Counter
from decimal import Decimal, InvalidOperation
import hashlib
from html import escape
import io
import json
import os
from pathlib import Path
import re
import sys
import tempfile

SCHEMA = "mira.c08.synthetic_product_rights.v1"
FIELDS = ("sku","title","description","price","currency","image_file",
          "rights_status","image_reuse_allowed","stock")
SKU = re.compile(r"SYN-[0-9]{3}\Z")
ART = re.compile(r"art-(?:[0-9]{3}|shared)\.svg\Z")
NAME = re.compile(r"[A-Za-z][A-Za-z0-9 _-]{2,59}\Z")
DESC = re.compile(r"[A-Za-z][A-Za-z0-9 ,.:-]{4,89}\Z")
PRICE = re.compile(r"(?:0|[1-9][0-9]{0,3})(?:[.,][0-9]{1,2})?\Z")
FORBIDDEN = re.compile(r"(?i)(?:https?://|www\.|[\w.+-]+@[\w.-]+\.[a-z]{2,}|"
                       r"\b(?:iban|password|secret|token|key|passport|bank|ssn)\b)")
CURRENCIES = frozenset({"USD","EUR","GBP"})
MAX_INPUT_BYTES = 32768
ISSUES = {
    "DUPLICATE_SKU": ("HIGH","HOLD: both duplicated records require unique fictional SKU"),
    "PROHIBITED_IMAGE_REUSE": ("HIGH","HOLD: both image references need original per-product art or verified reuse rights"),
    "IMAGE_RIGHTS_UNVERIFIED": ("HIGH","HOLD: no use or publish before verified commercial image permission"),
    "INVALID_PRICE": ("HIGH","HOLD: buyer must confirm strictly positive unambiguous price"),
    "UNSUPPORTED_CURRENCY": ("MEDIUM","HOLD: currency must be one of supported literal ISO codes"),
    "INVALID_STOCK": ("MEDIUM","HOLD: stock must be an unsigned integer"),
}

class SampleHold(ValueError):
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code

def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()

def _csv_bytes(headers, data):
    dest = io.StringIO(newline="")
    writer = csv.writer(dest, lineterminator="\n")
    writer.writerow(headers)
    writer.writerows(data)
    return dest.getvalue().encode("utf-8")

def _read(raw: bytes):
    if len(raw) > MAX_INPUT_BYTES:
        raise SampleHold("OVER_SYNTHETIC_32KB")
    if b"\x00" in raw:
        raise SampleHold("BINARY_INPUT")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeError:
        raise SampleHold("UTF8_REQUIRED") from None
    try:
        reader = csv.reader(io.StringIO(text, newline=""), strict=True)
        if tuple(next(reader, [])) != FIELDS:
            raise SampleHold("EXACT_NINE_COLUMN_HEADER_REQUIRED")
        rows = []
        for record in reader:
            if len(record) != len(FIELDS):
                raise SampleHold("COLUMN_COUNT_MISMATCH")
            if any(len(value) > 90 or "\r" in value or "\n" in value
                   or FORBIDDEN.search(value) or
                   value.lstrip().startswith(("=","+","@"))
                   for value in record):
                raise SampleHold("UNSAFE_OR_PRIVATE_CELL")
            row = dict(zip(FIELDS,record))
            if not SKU.fullmatch(row["sku"]):
                raise SampleHold("FICTIONAL_SKU_REQUIRED")
            if not NAME.fullmatch(row["title"]) or not DESC.fullmatch(row["description"]):
                raise SampleHold("FICTIONAL_TEXT_SCHEMA_REQUIRED")
            if not ART.fullmatch(row["image_file"]):
                raise SampleHold("LOCAL_DEMO_IMAGE_FILENAME_REQUIRED")
            if row["rights_status"] not in ("DEMO_ORIGINAL","UNVERIFIED"):
                raise SampleHold("RIGHTS_FLAG_UNSUPPORTED")
            if row["image_reuse_allowed"] not in ("YES","NO"):
                raise SampleHold("IMAGE_REUSE_FLAG_REQUIRED")
            rows.append((reader.line_num,row))
            if len(rows) > 10:
                raise SampleHold("EXACTLY_TEN_ROWS_REQUIRED")
    except csv.Error:
        raise SampleHold("MALFORMED_CSV") from None
    if len(rows) != 10:
        raise SampleHold("EXACTLY_TEN_ROWS_REQUIRED")
    return rows

def _money(value: str):
    clean = value.strip()
    if not PRICE.fullmatch(clean):
        return None
    try:
        amount = Decimal(clean.replace(",",".")).quantize(Decimal("0.01"))
        if Decimal("0.01") <= amount <= Decimal("9999.99"):
            return f"{amount:.2f}"
    except InvalidOperation:
        return None
    return None

def analyze(raw: bytes):
    rows = _read(raw)
    sku_map = defaultdict(list)
    art_map = defaultdict(list)
    for line,row in rows:
        sku_map[row["sku"]].append(line)
        art_map[row["image_file"]].append((line,row))
    events = []
    accepted = []
    blocked = []
    for line,row in rows:
        reasons = []
        if len(sku_map[row["sku"]]) > 1:
            reasons.append("DUPLICATE_SKU")
        group = art_map[row["image_file"]]
        if len(group) > 1 and any(x["image_reuse_allowed"] != "YES" for _,x in group):
            reasons.append("PROHIBITED_IMAGE_REUSE")
        if row["rights_status"] != "DEMO_ORIGINAL":
            reasons.append("IMAGE_RIGHTS_UNVERIFIED")
        price = _money(row["price"])
        if price is None:
            reasons.append("INVALID_PRICE")
        curr = row["currency"].strip().upper()
        if curr not in CURRENCIES:
            reasons.append("UNSUPPORTED_CURRENCY")
        stock = row["stock"].strip()
        if not re.fullmatch(r"(?:0|[1-9][0-9]{0,3})",stock):
            reasons.append("INVALID_STOCK")
        if reasons:
            blocked.append((line,row["sku"],reasons))
            for reason in sorted(set(reasons)):
                sev,remedy=ISSUES[reason]
                events.append((line,row["sku"],sev,reason,remedy))
        else:
            accepted.append({
                "sku":row["sku"], "title":row["title"], "description":row["description"],
                "price":price, "currency":curr,
                "image_file":row["image_file"],
                "rights_status":row["rights_status"],
                "stock":str(int(stock)),
            })
            if row["price"] != price:
                events.append((line,row["sku"],"INFO","PRICE_NORMALIZED",
                               "Synthetic preview only: canonical dot decimal with exactly two places"))
            if row["currency"] != curr:
                events.append((line,row["sku"],"INFO","CURRENCY_NORMALIZED",
                               "Synthetic preview only: uppercase ISO currency code"))
    events.sort(key=lambda x:(int(x[0]),str(x[3])))
    issues_csv = _csv_bytes(("csv_line","synthetic_sku","severity","code","resolution"),events)
    preview_columns = ("sku","title","description","price","currency","image_file","rights_status","stock")
    preview = _csv_bytes(preview_columns,[[r[k] for k in preview_columns] for r in accepted])
    result = {
        "schema":SCHEMA,
        "status":"HOLD_NOT_IMPORT_READY" if blocked else "SYNTHETIC_PREVIEW_ONLY",
        "row_count":len(rows),
        "safe_preview_row_count":len(accepted),
        "held_row_count":len(blocked),
        "held_synthetic_skus":sorted({sku for _,sku,_ in blocked}),
        "issues_by_code":dict(sorted(Counter(x[3] for x in events).items())),
        "source_sha256":sha(raw),
        "audit_csv_sha256":sha(issues_csv),
        "safe_preview_csv_sha256":sha(preview),
        "image_rights_verified_for_real_buyer":False,
        "all_images_are_synthetic_metadata_no_files_read":True,
        "customer_data_used":False,"buyer_contract_verified":False,
        "customer_images_reused":False,"real_store_published":False,
        "work_may_start":False,
        "note":"Synthetic-only test: a DEMO_ORIGINAL flag is NOT evidence of a third-party license."
    }
    return issues_csv, preview, result, accepted

def listing_html(product: dict | None, summary: dict) -> bytes:
    if product is None:
        raise SampleHold("NO_SAFE_SYNTHETIC_PREVIEW_CARD")
    sku=escape(product["sku"],quote=True)
    name=escape(product["title"],quote=True)
    desc=escape(product["description"],quote=True)
    price=escape(product["price"],quote=True)
    currency=escape(product["currency"],quote=True)
    stock=escape(product["stock"],quote=True)
    # Original placeholder, not a buyer's image, an image download or an import-ready asset.
    page=f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src 'none'; style-src 'unsafe-inline'; form-action 'none'">
<title>Synthetic catalog card — NOT FOR PUBLISHING</title>
<style>body{{font:16px system-ui,sans-serif;background:#f3f5f8;color:#17283a;padding:24px}}
main{{margin:auto;max-width:680px}}article{{background:#fff;border:1px solid #ccd4df;border-radius:14px;overflow:hidden}}
header,section{{padding:18px}}header{{background:#eef2f6}}svg{{display:block;width:100%;height:auto;background:#e8f0f3}}
h1{{font-size:1.55rem}}.price{{font-weight:750;font-size:1.4rem}}small{{line-height:1.5}}.hold{{background:#fff1df;padding:10px;border-radius:6px}}</style></head>
<body><main data-synthetic="true" data-publish="false">
<header><strong>FICTIONAL OFFLINE QA — NOT A CUSTOMER LISTING</strong>
<p class="hold" role="status">Overall input: {summary["status"]}; held rows: {summary["held_row_count"]}. No import, publication or checkout.</p></header>
<article data-demo-sku="{sku}" data-original-photo-rights-verified="false">
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 280" role="img"
aria-label="Original geometric placeholder illustration of a fictional accessory; not an actual product photograph">
<title>Original synthetic placeholder art</title>
<rect width="640" height="280" fill="#d9e7ee"/>
<rect x="215" y="46" width="210" height="180" rx="18" fill="#426d88"/>
<path d="M225 90L320 145L415 90" fill="none" stroke="#90c2d5" stroke-width="9"/>
<circle cx="320" cy="145" r="13" fill="#f3d9aa"/></svg>
<section><h1>{name}</h1><p>{desc}</p>
<p class="price">{currency} {price}</p>
<p>Stock: {stock} synthetic units</p>
<small>SKU {sku}. Demo image filename {escape(product["image_file"],quote=True)} is metadata only.
No image downloaded, used or licensed. This original SVG is a fictional placeholder.
No cart, payment, real product images or publishing controls.</small></section></article>
</main></body></html>
"""
    return page.encode("utf-8")

def atomic(path: Path, raw: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd,tmp = tempfile.mkstemp(prefix=".c08-",dir=str(path.parent))
    try:
        with os.fdopen(fd,"wb") as stream:
            stream.write(raw);stream.flush();os.fsync(stream.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)

def run(source: Path, outdir: Path):
    if source.is_symlink() or not source.is_file() or source.suffix.lower()!=".csv":
        raise SampleHold("LOCAL_REGULAR_SYNTHETIC_CSV_REQUIRED")
    if outdir.is_symlink() or (outdir.exists() and not outdir.is_dir()):
        raise SampleHold("UNSAFE_OUTPUT_DIRECTORY")
    names=("audit.csv","preview.csv","listing_card.html","summary.json")
    if any((outdir/name).resolve()==source.resolve() or (outdir/name).is_symlink()
           for name in names):
        raise SampleHold("SOURCE_OUTPUT_COLLISION")
    raw=source.read_bytes()
    audit,preview,summary,accepted=analyze(raw)
    card=listing_html(accepted[0] if accepted else None,summary)
    summary["listing_html_sha256"]=sha(card)
    summary["output_file_count"]=4
    atomic(outdir/"audit.csv",audit)
    atomic(outdir/"preview.csv",preview)
    atomic(outdir/"listing_card.html",card)
    atomic(outdir/"summary.json",(json.dumps(summary,indent=2,sort_keys=True)+"\n").encode())
    return summary

def cli(argv=None):
    p=argparse.ArgumentParser(description="Offline ten-fictional-product catalog safety and rights QA")
    p.add_argument("fixture",type=Path)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args(argv)
    try:
        result=run(args.fixture,args.out)
    except SampleHold as exc:
        print(json.dumps({"status":"HOLD","reason_code":exc.code,
                          "real_buyer_files_processed":False},sort_keys=True));return 2
    except OSError:
        print(json.dumps({"status":"HOLD","reason_code":"IO_ERROR",
                          "real_buyer_files_processed":False},sort_keys=True));return 2
    print(json.dumps({
        "status":result["status"],"total_rows":result["row_count"],
        "safe_preview_rows":result["safe_preview_row_count"],
        "held_rows":result["held_row_count"],
        "issues_by_code":result["issues_by_code"],
        "source_sha256":result["source_sha256"],
        "html_sha256":result["listing_html_sha256"],
        "real_store_published":False,
    },sort_keys=True))
    return 1 if result["held_row_count"] else 0

if __name__=="__main__":
    sys.exit(cli())
