"""Offline, synthetic text-insights pilot. NOT a production NLP model."""
import argparse,csv,json,re,collections,math
from pathlib import Path

STOP={"the","and","for","with","from","this","that","have","was","are","you","our","but","not","will","your","their","very","all"}
POS={"helpful","great","good","fast","happy","excellent","clear","resolved","easy","thank"}
NEG={"slow","broken","bad","failed","error","late","confusing","unhappy","missing","poor","issue"}
WORD=re.compile(r"[^\W_]+(?:'[^\W_]+)?",re.UNICODE)
def tokens(s):
    if not isinstance(s,str): raise ValueError("text must be string")
    return [w.lower() for w in WORD.findall(s) if len(w)>1]
def analyze(text):
    t=tokens(text)
    terms=[x for x in t if x not in STOP]
    plus=sum(w in POS for w in terms)
    minus=sum(w in NEG for w in terms)
    mood="positive" if plus>minus else "negative" if minus>plus else "neutral"
    keywords=[w for w,_ in collections.Counter(terms).most_common(5)]
    return {"sentiment_demo":mood,"positive_cues":plus,"negative_cues":minus,"keywords":keywords,"token_count":len(t)}
def run(src,dest):
    with open(src,"r",encoding="utf-8-sig",newline="") as f:
        rd=csv.DictReader(f)
        if not rd.fieldnames or "text" not in rd.fieldnames:raise ValueError("CSV must have text column")
        rows=list(rd)
    if len(rows)>100000:raise ValueError("too many rows for pilot")
    out=[]
    for i,row in enumerate(rows,1):
        if row.get("text") is None:raise ValueError(f"Malformed CSV line {i}")
        out.append({"row":i,**analyze(row["text"])})
    d=Path(dest);d.parent.mkdir(parents=True,exist_ok=True)
    if d.resolve()==Path(src).resolve():raise ValueError("never overwrite source")
    temp=d.with_suffix(d.suffix+".tmp")
    try:
        temp.write_text(json.dumps({"scope":"synthetic heuristic pilot, not trained NLP", "count":len(out),"records":out},ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
        temp.replace(d)
    finally:
        if temp.exists():temp.unlink()
    return len(out)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("input_csv");p.add_argument("output_json")
    a=p.parse_args();print("processed",run(a.input_csv,a.output_json))
