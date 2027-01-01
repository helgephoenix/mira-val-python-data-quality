#!/usr/bin/env python3
"""One private offline CSV reconciliation + HTML/CSV presentation command."""
import argparse,csv,hashlib,io,json,os,re,selectors,shutil,signal,stat,subprocess,sys,time
from pathlib import Path

COMPONENTS={
 "csv_to_event_json.py":"9c24a62c20bd95468fc55145d74b9ac654e526c1f947bf29c18d46c2aa5b5433",
 "direct_event_reconcile.cjs":"cac769e63ef85bf6da09ac1c0935b2c4d394165a3a42a2eb4d597d67cbf2f1e8",
 "event_qa.js":"5492c4dc21cd574ce409e4f0de03204240cb875c32abe73e93abd70e344b8493",
 "format_reconciliation_report.py":"d8939dc90650b6de9288fb3cfc2260b71242df3c6201469ac2d386b2b7499ed8",
 "LICENSE":"8e3420f1d4507dcf881cac806756057ead20cd56b5b26dfcf1bb2fe248468984"}
DEMO_CSV_SHA="88fb1678eff53ab201824bd2c10ca2f769a0521afd3f19fc35016b0554292961"
INPUT_CAP=1024*1024;RESULT_CAP=2*1024*1024;REPORT_CAP=8*1024*1024
MAX_EVENTS=10000
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}\Z")
DIR_FLAGS=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC

class Hold(ValueError):pass
def need(condition,reason):
 if not condition:raise Hold(reason)
def sha(data):return hashlib.sha256(data).hexdigest()
def pin(data):return {"bytes":len(data),"sha256":sha(data)}
def encoded(obj):return (json.dumps(obj,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def pairs(items):
 result={}
 for k,v in items:
  need(k not in result,"DUPLICATE_OUTPUT_JSON_FIELD");result[k]=v
 return result
def nonfinite(_):raise Hold("NONFINITE_OUTPUT_JSON")
def strict(data):return json.loads(data.decode("utf-8"),object_pairs_hook=pairs,parse_constant=nonfinite)
def name(value,suffix=None):
 need(isinstance(value,str) and NAME.fullmatch(value) and (suffix is None or value.endswith(suffix)),"LOCAL_BASENAME_REQUIRED")
 return value
def sig(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_size,s.st_ctime_ns,s.st_mtime_ns)
def read_at(fd,leaf,cap,allow_empty=False):
 leaf=name(leaf)
 f=os.open(leaf,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=fd)
 try:
  before=os.fstat(f)
  need(stat.S_ISREG(before.st_mode) and before.st_uid==os.geteuid() and
       (0 if allow_empty else 1)<=before.st_size<=cap,"FILE_SIZE_TYPE_OWNER")
  raw=bytearray()
  while len(raw)<=cap:
   part=os.read(f,min(65536,cap+1-len(raw)))
   if not part:break
   raw.extend(part)
  after=os.fstat(f);named=os.stat(leaf,dir_fd=fd,follow_symlinks=False)
  need(len(raw)==before.st_size and sig(before)==sig(after)==sig(named),"FILE_CHANGED")
  return bytes(raw)
 finally:os.close(f)
def put_at(fd,leaf,data,mode=0o600):
 f=os.open(name(leaf),os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,mode,dir_fd=fd)
 with os.fdopen(f,"wb") as file:
  file.write(data);file.flush();os.fsync(file.fileno())
 os.fsync(fd)
def private_dir(fd):
 s=os.fstat(fd)
 need(stat.S_ISDIR(s.st_mode) and s.st_uid==os.geteuid() and stat.S_IMODE(s.st_mode)&0o077==0,"PRIVATE_DIRECTORY_REQUIRED")
 return (s.st_dev,s.st_ino)
def identity_at(fd,leaf,pair):
 s=os.stat(leaf,dir_fd=fd,follow_symlinks=False)
 need(stat.S_ISDIR(s.st_mode) and (s.st_dev,s.st_ino)==pair,"DIRECTORY_IDENTITY_DRIFT")
def trusted_runtime(executable,label):
 # PATH is a discovery hint, not authority to execute user-owned code.
 # Trust the OS-managed binary only; do not claim a sandbox or trust root-level
 # package replacements. User-writable runtime installations need separate pins.
 reason="UNTRUSTED_"+label+"_RUNTIME"
 need(isinstance(executable,str) and bool(executable),reason)
 p=Path(executable).resolve(strict=True);s=p.stat()
 need(os.path.isabs(str(p)) and stat.S_ISREG(s.st_mode) and s.st_uid==0 and
      s.st_mode&0o022==0 and os.access(str(p),os.X_OK) and not os.access(str(p),os.W_OK),reason)
 for parent in p.parents:
  ps=parent.stat()
  need(stat.S_ISDIR(ps.st_mode) and ps.st_uid==0 and not os.access(str(parent),os.W_OK),reason)
 if label=="NODE":need(p.name in ("node","nodejs"),reason)
 return str(p),sig(s)
def runtime_unchanged(path,identity,label):
 need(trusted_runtime(path,label)==(path,identity),"RUNTIME_IDENTITY_DRIFT_"+label)
def terminate(p):
 if p.poll() is not None:return
 try:os.killpg(p.pid,signal.SIGTERM)
 except ProcessLookupError:return
 try:p.wait(timeout=2)
 except subprocess.TimeoutExpired:
  try:os.killpg(p.pid,signal.SIGKILL)
  except ProcessLookupError:pass
  p.wait(timeout=2)
def run_capped(argv,cwd,deadline,stdout_cap):
 # No shell, no user-controlled executable, no inherited application credentials.
 env={"PATH":"/usr/bin:/bin","LANG":"C.UTF-8","LC_ALL":"C.UTF-8","NO_COLOR":"1"}
 expires=min(deadline,time.monotonic()+15)
 need(time.monotonic()<expires,"RUN_DEADLINE")
 p=subprocess.Popen(argv,cwd=cwd,env=env,stdin=subprocess.DEVNULL,
       stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
 buffers={"stdout":bytearray(),"stderr":bytearray()};caps={"stdout":stdout_cap,"stderr":65536}
 try:
  with selectors.DefaultSelector() as sel:
   for label,stream in (("stdout",p.stdout),("stderr",p.stderr)):
    os.set_blocking(stream.fileno(),False);sel.register(stream,selectors.EVENT_READ,label)
   while sel.get_map():
    remaining=expires-time.monotonic();need(remaining>0,"RUN_TIMEOUT")
    for key,_ in sel.select(min(.25,remaining)):
     try:block=os.read(key.fileobj.fileno(),65536)
     except BlockingIOError:continue
     if not block:sel.unregister(key.fileobj);continue
     target=buffers[key.data];need(len(target)+len(block)<=caps[key.data],"RUN_OUTPUT_CAP")
     target.extend(block)
   rc=p.wait(timeout=max(.01,expires-time.monotonic()))
 except BaseException:
  terminate(p);raise
 finally:
  p.stdout.close();p.stderr.close()
 return rc,bytes(buffers["stdout"]),bytes(buffers["stderr"])
def run_step(label,argv,stage_path,stagefd,deadline,cap):
 rc,out,err=run_capped(argv,stage_path,deadline,cap)
 put_at(stagefd,label+".stdout",out);put_at(stagefd,label+".stderr",err)
 need(rc==0 and not err,"COMPONENT_HOLD_"+label.upper())
 return out,{"rc":rc,"stdout":pin(out),"stderr":pin(err)}
def csv_rows(data,expected_header):
 try:reader=csv.reader(io.StringIO(data.decode("utf-8"),newline=""),strict=True);rows=list(reader)
 except (UnicodeError,csv.Error):raise Hold("CSV_PRESENTATION_INVALID")
 need(bool(rows) and rows[0]==expected_header and all(len(r)==len(expected_header) for r in rows[1:]),
      "CSV_PRESENTATION_SCHEMA")
 return rows[1:]
def main():
 parser=argparse.ArgumentParser(description=__doc__)
 parser.add_argument("--input",required=True,help="authorized CSV basename beside this command")
 parser.add_argument("--out",required=True,help="fresh output directory basename")
 parser.add_argument("--kind",required=True,choices=("synthetic-public-demo","local-unverified"))
 args=parser.parse_args()
 root_path=Path(__file__).absolute().parent
 rootfd=os.open(str(root_path),DIR_FLAGS);runfd=None;stagefd=None;presentationfd=None
 steps={};stage_label="preflight"
 try:
  private_dir(rootfd);input_name=name(args.input,".csv");out_name=name(args.out)
  input_data=read_at(rootfd,input_name,INPUT_CAP);input_sha=sha(input_data)
  if args.kind=="synthetic-public-demo":need(input_sha==DEMO_CSV_SHA,"DEMO_KIND_REQUIRES_EXACT_PUBLIC_FIXTURE")
  components={leaf:read_at(rootfd,leaf,256*1024) for leaf in COMPONENTS}
  need(all(sha(components[leaf])==h for leaf,h in COMPONENTS.items()),"COMPONENT_SOURCE_PIN_MISMATCH")
  node=shutil.which("node")
  need(node is not None,"NODE_NOT_FOUND")
  node,node_identity=trusted_runtime(node,"NODE")
  py,py_identity=trusted_runtime(sys.executable,"PYTHON")
  # Freeze the verified component bytes and exact authorized input into a fresh
  # private stage. Old release files and user input are never overwritten.
  os.mkdir(out_name,0o700,dir_fd=rootfd)
  runfd=os.open(out_name,DIR_FLAGS,dir_fd=rootfd);run_identity=private_dir(runfd)
  os.mkdir("stage",0o700,dir_fd=runfd)
  stagefd=os.open("stage",DIR_FLAGS,dir_fd=runfd);stage_identity=private_dir(stagefd)
  stage_path=root_path/out_name/"stage"
  for leaf,data in components.items():put_at(stagefd,leaf,data,0o400)
  put_at(stagefd,"input.csv",input_data,0o400)
  deadline=time.monotonic()+45
  runtime_unchanged(py,py_identity,"PYTHON")
  stage_label="convert"
  out,steps[stage_label]=run_step(stage_label,[py,"-I","-B",str(stage_path/"csv_to_event_json.py"),
          "--input","input.csv","--out","converted.json"],stage_path,stagefd,deadline,65536)
  converted=read_at(stagefd,"converted.json",INPUT_CAP)
  converted_obj=strict(converted)
  need(isinstance(converted_obj,list) and len(converted_obj)<=MAX_EVENTS,"CONVERTED_EVENT_ARRAY_LIMIT")
  runtime_unchanged(node,node_identity,"NODE")
  stage_label="reconcile"
  reconciliation,steps[stage_label]=run_step(stage_label,[node,str(stage_path/"direct_event_reconcile.cjs"),
          "--input","converted.json"],stage_path,stagefd,deadline,RESULT_CAP)
  result=strict(reconciliation)
  need(isinstance(result,dict) and isinstance(result.get("summary"),dict),"RECONCILIATION_RESULT_SCHEMA")
  summary=result["summary"]
  for k in ("input_events","orders"):
   need(type(summary.get(k)) is int and 0<=summary[k]<=MAX_EVENTS,"RECONCILIATION_COUNT")
  need(summary["input_events"]==len(converted_obj),"RECONCILIATION_INPUT_COUNT")
  put_at(stagefd,"reconciliation.json",reconciliation)
  runtime_unchanged(py,py_identity,"PYTHON")
  stage_label="present"
  out,steps[stage_label]=run_step(stage_label,[py,"-I","-B",str(stage_path/"format_reconciliation_report.py"),
          "--input","reconciliation.json","--out","presentation","--kind",args.kind],
          stage_path,stagefd,deadline,65536)
  presentationfd=os.open("presentation",DIR_FLAGS,dir_fd=stagefd);presentation_identity=private_dir(presentationfd)
  mraw=read_at(presentationfd,"COMPLETE.json",65536);m=strict(mraw)
  report_names={"reconciliation-report.html","summary.csv","orders.csv","event-audit.csv","source-result.json"}
  need(isinstance(m,dict) and m.get("schema")=="mira.reconciliation-presentation.v1" and m.get("kind")==args.kind and
       m.get("source_result_sha256")==sha(reconciliation) and m.get("source_summary")==summary and
       isinstance(m.get("files"),dict) and set(m["files"])==report_names,"PRESENTATION_MANIFEST")
  for flag in ("new_reconciliation_performed","client_acceptance_verified","funding_verified",
               "live_integration_verified","production_ready"):
   need(m.get(flag) is False,"PRESENTATION_SCOPE_FLAG")
  report={leaf:read_at(presentationfd,leaf,REPORT_CAP) for leaf in sorted(report_names)}
  need(sum(map(len,report.values()))<=16*1024*1024 and all(pin(report[k])==m["files"][k] for k in report) and
       report["source-result.json"]==reconciliation,"PRESENTATION_FILE_PIN")
  summary_rows=csv_rows(report["summary.csv"],["metric","value"])
  need(len(summary_rows)==len(summary) and len({r[0] for r in summary_rows})==len(summary) and
       dict(summary_rows)=={k:str(v) for k,v in summary.items()},"SUMMARY_CSV_MISMATCH")
  order_rows=csv_rows(report["orders.csv"],["order_id","sale_cents","refunded_cents","derived_net_cents"])
  audit_rows=csv_rows(report["event-audit.csv"],["index","category","event_id","recorded_status_or_reason"])
  need(len(order_rows)==summary["orders"] and len(audit_rows)==summary["input_events"] and
       [r[0] for r in audit_rows]==[str(i) for i in range(summary["input_events"])],"PRESENTATION_ROW_COUNTS")
  identity_at(stagefd,"presentation",presentation_identity)
  identity_at(runfd,"stage",stage_identity);identity_at(rootfd,out_name,run_identity)
  need(all(sha(read_at(stagefd,k,256*1024))==COMPONENTS[k] for k in components) and
       read_at(stagefd,"input.csv",INPUT_CAP)==input_data,"STAGED_COMPONENT_OR_INPUT_DRIFT")
  # Publish only verified outputs to the top-level result directory; stage is
  # private evidence and contains the input/intermediate data. No cleanup or replay.
  runtime_unchanged(node,node_identity,"NODE")
  runtime_unchanged(py,py_identity,"PYTHON")
  stage_label="publish"
  final_files={"converted-events.json":converted,"reconciliation.json":reconciliation,
               **{k:report[k] for k in report_names if k!="source-result.json"}}
  for leaf,data in final_files.items():put_at(runfd,leaf,data)
  need(all(read_at(runfd,k,REPORT_CAP)==data for k,data in final_files.items()),"FINAL_FILE_READBACK")
  identity_at(rootfd,out_name,run_identity)
  complete={"schema":"mira.direct-v3.csv-one-command.actual.v1","status":"COMPLETE_LOCAL_ONLY","kind":args.kind,
       "source_csv_sha256":input_sha,"component_source_pins":COMPONENTS,"steps":steps,"summary":summary,
       "trusted_runtime_identities":{"node":{"resolved":node,"stat":list(node_identity)},
                                     "python":{"resolved":py,"stat":list(py_identity)}},
       "presentation_manifest_sha256":sha(mraw),"output_files":{k:pin(data) for k,data in final_files.items()},
       "csv_rows":{"summary":len(summary_rows),"orders":len(order_rows),"events":len(audit_rows)},
       "client_acceptance_verified":False,"funding_verified":False,"live_integration_verified":False,
       "production_ready":False,"network_used":False,"private_stage_retained":True}
  put_at(runfd,"COMPLETE.json",encoded(complete))
  print("COMPLETE_LOCAL_ONLY")
  return 0
 except (Hold,OSError,ValueError,TypeError,KeyError,UnicodeError,subprocess.SubprocessError) as error:
  # Do not expose customer values in diagnostics. A partial output directory is
  # never accepted, automatically removed or overwritten.
  reason=str(error) if isinstance(error,Hold) else type(error).__name__
  if runfd is not None:
   try:put_at(runfd,"HOLD.json",encoded({"status":"HOLD_NO_COMPLETE","stage":stage_label,"reason":reason,"steps":steps}))
   except OSError:pass
  print("HOLD "+reason,file=sys.stderr)
  return 2
 finally:
  for fd in (presentationfd,stagefd,runfd,rootfd):
   if fd is not None:os.close(fd)
if __name__=="__main__":raise SystemExit(main())
