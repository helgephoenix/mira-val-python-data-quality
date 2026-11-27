"""Synthetic, offline Gumroad sale/refund event ledger to Airtable upsert payload."""
import json
import sqlite3

def validate(form):
    kind = str(form.get("resource_name", "")).lower()
    if kind not in ("sale", "refund"):
        raise ValueError("Unsupported event")
    sid = str(form.get("sale_id", "")).strip()
    if not sid or len(sid)>150:
        raise ValueError("Invalid sale_id")
    email = str(form.get("email", "")).strip().lower()
    if (kind=="sale" and not email) or (email and "@" not in email):
        raise ValueError("Invalid email")
    price = form.get("price")
    if price is None or price=="":
        if kind=="sale": raise ValueError("Missing sale price")
        cents=None
    else:
        raw=str(price)
        if not raw.isascii() or not raw.isdigit():
            raise ValueError("Price must be integer cents")
        cents=int(raw)
    currency=str(form.get("currency", "")).upper()
    if kind=="sale" and len(currency)!=3:
        raise ValueError("Invalid currency")
    return dict(kind=kind,sale_id=sid,email=email,cents=cents,currency=currency)

def open_ledger(path):
    db=sqlite3.connect(str(path))
    db.execute("""CREATE TABLE IF NOT EXISTS events (
        event_key TEXT PRIMARY KEY, sale_id TEXT NOT NULL,
        kind TEXT NOT NULL, payload TEXT NOT NULL,
        delivered INTEGER NOT NULL DEFAULT 0)""")
    db.commit()
    return db

def record_event(db, form):
    ev=validate(form)
    with db:
        cur=db.execute(
            "INSERT OR IGNORE INTO events(event_key,sale_id,kind,payload) VALUES(?,?,?,?)",
            (ev["kind"]+":"+ev["sale_id"],ev["sale_id"],ev["kind"],json.dumps(ev)))
    return cur.rowcount==1

def pending_count(db):
    return db.execute("SELECT COUNT(*) FROM events WHERE delivered=0").fetchone()[0]

def current_sale(db,sid):
    rows=db.execute("SELECT kind,payload FROM events WHERE sale_id=?",(sid,)).fetchall()
    if not rows: raise KeyError(sid)
    sales=[json.loads(p) for k,p in rows if k=="sale"]
    refunds=[json.loads(p) for k,p in rows if k=="refund"]
    ev=sales[0] if sales else refunds[0]
    return {"SaleKey":sid, "SaleId":sid,
            "Email":ev["email"],"AmountCents":ev["cents"],
            "Currency":ev["currency"],
            "Status":"refunded" if refunds else "paid"}

def flush(db, send):
    ids=[x[0] for x in db.execute(
        "SELECT DISTINCT sale_id FROM events WHERE delivered=0 ORDER BY sale_id")]
    result=0
    for sid in ids:
        fields=current_sale(db,sid)
        if not fields["Email"] or fields["AmountCents"] is None:
            raise ValueError("Incomplete event cannot be synced")
        payload={"records":[{"fields":fields}],
                 "performUpsert":{"fieldsToMergeOn":["SaleKey"]}}
        # send() is a synthetic callback; failure does NOT acknowledge events.
        send(payload)
        with db:db.execute("UPDATE events SET delivered=1 WHERE sale_id=?",(sid,))
        result+=1
    return result

if __name__=="__main__":
    import tempfile
    from pathlib import Path
    with tempfile.TemporaryDirectory() as tmp:
        db=open_ledger(Path(tmp)/"synthetic.sqlite3")
        sample={"resource_name":"sale","sale_id":"SYN-001",
                "email":"buyer@example.invalid","price":"1299","currency":"USD"}
        record_event(db,sample)
        record_event(db,sample)
        calls=[]
        flush(db,calls.append)
        print(json.dumps({"synthetic":True,"simulated_airtable_requests":calls,
                          "pending":pending_count(db)},indent=2))
        db.close()
