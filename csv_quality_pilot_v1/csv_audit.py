"""Mira Val CSV QA Pilot. Offline-only stdlib deliverable; source values never leave input."""
from __future__ import annotations
import argparse,csv,hashlib,html,io,json,os,uuid,sys
from decimal import Decimal,InvalidOperation
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
def atomic(p:Path,data:bytes):
 p.parent.mkdir(parents=True,exist_ok=True)
 tmp=p.with_name("."+p.name+"."+uuid.uuid4().hex+".tmp")
 with tmp.open("xb") as f:f.write(data);f.flush();os.fsync(f.fileno())
 os.replace(tmp,p)
def inspect(src:Path,schema:Path,limit:int=20_000_000)->dict:
 if src.is_symlink() or not src.is_file() or src.stat().st_size>limit:raise ValueError("CSV missing/symlink/over max size")
 if schema.is_symlink() or not schema.is_file() or schema.stat().st_size>100_000:raise ValueError("schema missing/symlink/over max size")
 body=src.read_bytes()
 if b"\x00" in body:raise ValueError("binary CSV")
 try:content=body.decode("utf-8-sig")
 except UnicodeError as exc:raise ValueError("CSV must be utf-8") from exc
 spec=json.loads(schema.read_text("utf-8-sig"))
 if set(spec)!={"required","unique","numeric","allowed"}:raise ValueError("unsupported schema keys")
 if any(not isinstance(spec[x],list) or any(not isinstance(y,str) for y in spec[x]) for x in ("required","unique","numeric")):raise ValueError("invalid column list")
 if not isinstance(spec["allowed"],dict) or any(not isinstance(v,list) or any(not isinstance(k,str) for k in v) for v in spec["allowed"].values()):raise ValueError("invalid allowed options")
 try:dia=csv.Sniffer().sniff(content[:8192],delimiters=",;\t|")
 except csv.Error:dia=csv.excel
 reader=csv.reader(io.StringIO(content,newline=""),dialect=dia,strict=True)
 try:head=[x.strip() for x in next(reader)]
 except StopIteration:raise ValueError("empty CSV")
 if not head or any(not x for x in head) or len(set(head))!=len(head):raise ValueError("invalid/duplicate headings")
 needs=set(spec["required"]+spec["unique"]+spec["numeric"]+list(spec["allowed"]))
 if not needs.issubset(head):raise ValueError("missing columns: "+", ".join(sorted(needs-set(head))))
 seen={k:set() for k in spec["unique"]}
 issues=[];counts={};records=0
 def warn(line,col,reason):
  counts[reason]=counts.get(reason,0)+1
  if len(issues)<1000:issues.append({"line":line,"column":col,"issue":reason})
 for cells in reader:
  records+=1;line=reader.line_num
  if len(cells)!=len(head):
   warn(line,"*","wrong_column_count");continue
  row=dict(zip(head,cells))
  for col in spec["required"]:
   if not row[col].strip():warn(line,col,"missing_required")
  for col in spec["unique"]:
   val=row[col].strip()
   if val:
    if val in seen[col]:warn(line,col,"duplicate_unique")
    else:seen[col].add(val)
  for col in spec["numeric"]:
   v=row[col].strip()
   if not v:continue
   try:
    if not Decimal(v).is_finite():raise InvalidOperation()
   except InvalidOperation:warn(line,col,"invalid_numeric")
  for col,allowed in spec["allowed"].items():
   v=row[col].strip()
   if v and v not in allowed:warn(line,col,"value_not_allowed")
 return {"schema":"mira.csv.audit.v1","sourceSHA256":H(body),"schemaSHA256":H(schema.read_bytes()),
 "recordsChecked":records,"columns":head,"problems":sum(counts.values()),"issueCounts":counts,
 "sampleIssues":issues,"truncated":sum(counts.values())>len(issues),
 "status":"PASS" if not counts else "DATA_ERRORS","privacy":"No input field values appear in output"}
def html_page(r:dict)->str:
 trs="".join("<tr><td>"+str(x["line"])+"</td><td>"+html.escape(x["column"])+"</td><td>"+html.escape(x["issue"])+"</td></tr>" for x in r["sampleIssues"])
 return ("<!doctype html><html lang='en'><meta charset='utf-8'><title>Mira Val CSV QA</title>"
 "<style>body{font:16px/1.5 system-ui,sans-serif;max-width:980px;margin:3rem auto}th,td{border-bottom:1px solid #ccc;padding:8px}table{width:100%;text-align:left}</style>"
 "<h1>Mira Val — CSV Quality Pilot</h1><p>Status: <strong>"+r["status"]+
 "</strong></p><p>Rows: "+str(r["recordsChecked"])+" / Issues: "+str(r["problems"])+
 "</p><p>Input SHA256: <code>"+r["sourceSHA256"]+"</code></p>"
 "<table><tr><th>Line</th><th>Column</th><th>Issue</th></tr>"+trs+
 "</table><p>Offline audit. No customer values included. Not an external certification.</p></html>\n")
def cli(argv=None):
 p=argparse.ArgumentParser(description="Offline input quality assurance, no APIs")
 p.add_argument("--input",required=True,type=Path);p.add_argument("--schema",required=True,type=Path)
 p.add_argument("--out",required=True,type=Path)
 a=p.parse_args(argv)
 try:
  r=inspect(a.input,a.schema)
  atomic(a.out/"audit.json",(json.dumps(r,sort_keys=True,indent=2)+"\n").encode())
  atomic(a.out/"report.html",html_page(r).encode())
  print(json.dumps({"status":r["status"],"rows":r["recordsChecked"],"issues":r["problems"],
   "auditSHA256":H((a.out/"audit.json").read_bytes()),
   "htmlSHA256":H((a.out/"report.html").read_bytes())},sort_keys=True))
  return 0 if r["status"]=="PASS" else 2
 except (ValueError,OSError,csv.Error) as exc:
  print("INPUT_HOLD: "+str(exc),file=sys.stderr);return 3
if __name__=="__main__":raise SystemExit(cli())
