"""Export the synthetic text-insights JSON as a tabular CSV with a summary."""
import argparse,csv,json,collections,os
from pathlib import Path

def export(json_file,csv_file,summary_file):
    p=Path(json_file)
    payload=json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(payload,dict) or not isinstance(payload.get("records"),list):
        raise ValueError("Malformed source payload")
    records=payload["records"]
    rows=[]
    for item in records:
        if not isinstance(item,dict):raise ValueError("Invalid record")
        rows.append({
            "row":item["row"],
            "sentiment_demo":item["sentiment_demo"],
            "positive_cues":item["positive_cues"],
            "negative_cues":item["negative_cues"],
            "token_count":item["token_count"],
            "keywords":" | ".join(item["keywords"])
        })
    dest=Path(csv_file);summary=Path(summary_file)
    if len({p.resolve(),dest.resolve(),summary.resolve()})!=3:
        raise ValueError("Inputs/outputs must be distinct")
    for x in (dest,summary): x.parent.mkdir(parents=True,exist_ok=True)
    tmp=dest.with_suffix(dest.suffix+".tmp")
    try:
        with tmp.open("w",newline="",encoding="utf-8-sig") as f:
            w=csv.DictWriter(f,fieldnames=["row","sentiment_demo","positive_cues","negative_cues","token_count","keywords"])
            w.writeheader();w.writerows(rows)
        os.replace(tmp,dest)
    finally:
        if tmp.exists():tmp.unlink()
    counter=collections.Counter(item["sentiment_demo"] for item in rows)
    result={"count":len(rows),"sentiment_demo_counts":dict(sorted(counter.items())),"limits":"English cue-list heuristic, no model accuracy guarantee"}
    tmp=summary.with_suffix(summary.suffix+".tmp")
    try:
        tmp.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
        os.replace(tmp,summary)
    finally:
        if tmp.exists():tmp.unlink()
    return result
if __name__=="__main__":
    a=argparse.ArgumentParser();a.add_argument("source");a.add_argument("csv");a.add_argument("summary")
    x=a.parse_args();print(json.dumps(export(x.source,x.csv,x.summary)))
