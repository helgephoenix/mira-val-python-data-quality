#!/usr/bin/env python3
"""Strict local CSV → event JSON adapter for Mira Val Direct V3; no reconciliation."""
import argparse
import csv
import io
import json
import os
from pathlib import Path
import re
import stat
import sys

FIELDS=("event_id","order_id","type","amount_cents","occurred_at")
MAX_BYTES=1024*1024
MAX_EVENTS=10000
MAX_INTEGER=9007199254740991
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}\Z")
CENTS=re.compile(r"-?(?:0|[1-9][0-9]{0,15})\Z")
DIR_FLAGS=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC

class Invalid(ValueError):pass
def fail(reason):raise Invalid(reason)
def basename(name,suffix):
    if not isinstance(name,str) or not NAME.fullmatch(name) or not name.endswith(suffix):
        fail("LOCAL_BASENAME_REQUIRED")
    return name
def sig(s):return s.st_dev,s.st_ino,s.st_size,s.st_ctime_ns,s.st_mtime_ns,s.st_mode,s.st_uid
def read(rootfd,name):
    fd=os.open(basename(name,".csv"),os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=rootfd)
    try:
        before=os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_uid!=os.geteuid() or not 1<=before.st_size<=MAX_BYTES:
            fail("INPUT_SIZE_TYPE_OWNER")
        raw=bytearray()
        while len(raw)<=MAX_BYTES:
            part=os.read(fd,min(65536,MAX_BYTES+1-len(raw)))
            if not part:break
            raw.extend(part)
        after=os.fstat(fd);named=os.stat(name,dir_fd=rootfd,follow_symlinks=False)
        if len(raw)!=before.st_size or sig(before)!=sig(after) or sig(after)!=sig(named):
            fail("INPUT_CHANGED")
        return bytes(raw)
    finally:os.close(fd)
def strict_quoting(text):
    # csv.reader(strict=True) alone accepts a bare quote embedded in an
    # unquoted field. This finite, linear scanner enforces quoting boundaries.
    # LF and CRLF record endings are allowed; quoted data remains unchanged.
    START,BARE,QUOTED,AFTER=range(4)
    state=START;i=0
    while i<len(text):
        c=text[i]
        if state==QUOTED:
            if c=='"':state=AFTER
            i+=1;continue
        if state==AFTER and c=='"':
            state=QUOTED;i+=1;continue  # doubled quote inside a quoted field
        if c==",":
            state=START;i+=1;continue
        if c=="\n":
            state=START;i+=1;continue
        if c=="\r":
            if i+1>=len(text) or text[i+1]!="\n":fail("CSV_BARE_CR")
            state=START;i+=2;continue
        if state==AFTER:fail("CSV_AFTER_CLOSING_QUOTE")
        if c=='"':
            if state!=START:fail("CSV_BARE_QUOTE")
            state=QUOTED
        else:state=BARE
        i+=1
    if state==QUOTED:fail("CSV_UNCLOSED_QUOTE")
def convert(raw):
    try:text=raw.decode("utf-8",errors="strict")
    except UnicodeError:fail("INVALID_UTF8")
    strict_quoting(text)
    csv.field_size_limit(MAX_BYTES)
    reader=csv.reader(io.StringIO(text,newline=""),delimiter=",",quotechar='"',
                      doublequote=True,strict=True,skipinitialspace=False)
    try:
        header=next(reader,None)
        if header is None:fail("MISSING_HEADER")
        if len(set(header))!=len(header):fail("DUPLICATE_HEADER")
        if len(header)!=len(FIELDS) or set(header)!=set(FIELDS):fail("HEADER_SCHEMA")
        positions={name:header.index(name) for name in FIELDS}
        events=[]
        for row in reader:
            if len(events)>=MAX_EVENTS:fail("EVENT_LIMIT")
            if row==header:fail("REPEATED_HEADER_ROW")
            if len(row)!=len(FIELDS):fail("ROW_WIDTH")
            value=row[positions["amount_cents"]]
            if not CENTS.fullmatch(value):fail("INVALID_INTEGER_CENTS")
            amount=int(value)
            if abs(amount)>MAX_INTEGER:fail("UNSAFE_INTEGER_CENTS")
            event={field:(amount if field=="amount_cents" else row[positions[field]])
                   for field in FIELDS}
            events.append(event)
    except csv.Error:fail("INVALID_CSV")
    # Keep every string field exactly; only the declared amount is converted
    # to an exact integer. The pinned core handles the business schema.
    result=(json.dumps(events,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode("utf-8")
    if len(result)>MAX_BYTES:fail("OUTPUT_EXCEEDS_V3_INPUT_LIMIT")
    return result,len(events)
def put(rootfd,name,data):
    name=basename(name,".json")
    fd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=rootfd)
    with os.fdopen(fd,"wb") as file:
        file.write(data);file.flush();os.fsync(file.fileno())
    os.fsync(rootfd)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input",required=True,help="authorized CSV basename beside this source")
    parser.add_argument("--out",required=True,help="fresh JSON basename beside this source")
    args=parser.parse_args()
    rootfd=os.open(str(Path(__file__).absolute().parent),DIR_FLAGS)
    try:
        owner=os.fstat(rootfd)
        if owner.st_uid!=os.geteuid() or stat.S_IMODE(owner.st_mode)&0o077:fail("PRIVATE_DIRECTORY_REQUIRED")
        # No output is opened until the complete input passes.
        raw=read(rootfd,args.input)
        converted,count=convert(raw)
        put(rootfd,args.out,converted)
        print("CSV_CONVERTED "+str(count))
        return 0
    except (Invalid,OSError,UnicodeError,ValueError) as error:
        print("HOLD "+(str(error) if isinstance(error,Invalid) else type(error).__name__),file=sys.stderr)
        return 2
    finally:os.close(rootfd)
if __name__=="__main__":raise SystemExit(main())
