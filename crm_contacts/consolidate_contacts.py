#!/usr/bin/env python3
"""Conservative CSV contact consolidation demo. Synthetic data only; stdlib."""
from __future__ import annotations
import argparse, csv, json, re
from collections import OrderedDict
from pathlib import Path

FIELDS = ("name", "email", "phone", "company", "source")
ALIASES = {
    "name": {"name", "full name", "contact", "contact name", "customer name"},
    "email": {"email", "email address", "e-mail", "e mail"},
    "phone": {"phone", "phone number", "telephone", "mobile"},
    "company": {"company", "business", "organisation", "organization"},
}
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

def normalize_header(value: str) -> str:
    h = " ".join((value or "").lower().replace("_", " ").replace("-", " ").split())
    for k, names in ALIASES.items():
        if h in names:
            return k
    return ""

def normalize_contact(raw: dict, source: str) -> dict:
    obj = {k: "" for k in FIELDS}
    obj["source"] = source
    for k, v in raw.items():
        target = normalize_header(k)
        if not target:
            continue
        value = " ".join(str(v or "").strip().split())
        if target == "email":
            value = value.lower().replace(" ", "")
        if target == "phone":
            value = re.sub(r"[^0-9+]", "", value)
            if value.count("+") > 1 or ("+" in value and not value.startswith("+")):
                value = ""
        obj[target] = value
    return obj

def consolidate(paths: list[Path], output: Path) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    master: OrderedDict[str, dict] = OrderedDict()
    review: list[dict] = []
    import_log = []
    all_phones = {}
    rows_read = 0
    for path in paths:
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if not reader.fieldnames:
                raise ValueError("Missing CSV header in " + str(path))
            if not any(normalize_header(x) in ("email", "phone") for x in reader.fieldnames):
                raise ValueError("No email/phone column in " + str(path))
            n = 0
            for row in reader:
                n += 1
                entry = normalize_contact(row, path.name)
                email, phone = entry["email"], entry["phone"]
                reasons = []
                if email and not EMAIL_RE.fullmatch(email):
                    reasons.append("invalid_email")
                if phone and len(re.sub(r"\D", "", phone)) < 7:
                    reasons.append("short_phone")
                if not email and not phone:
                    reasons.append("no_contact_key")
                if reasons:
                    review.append({**entry, "reason": ";".join(reasons)})
                    continue
                if email:
                    key = "email:" + email
                else:
                    # Never assume that two people sharing a phone are the same person.
                    key = "unkeyed:" + path.name + ":" + str(n)
                    if phone in all_phones:
                        review.append({**entry, "reason": "shared_phone_without_email"})
                        continue
                if key in master:
                    prior = master[key]
                    conflict = [k for k in ("name", "phone", "company") if prior[k] and entry[k] and prior[k].casefold() != entry[k].casefold()]
                    if conflict:
                        review.append({**entry, "reason": "conflicting_" + ",".join(conflict)})
                        continue
                    for field in ("name", "phone", "company"):
                        if not prior[field]:
                            prior[field] = entry[field]
                    if entry["source"] not in prior["source"].split(";"):
                        prior["source"] += ";" + entry["source"]
                else:
                    master[key] = entry
                if phone:
                    all_phones.setdefault(phone, key)
            rows_read += n
            import_log.append({"source_file": path.name, "source_rows": n})
    for key, row in master.items():
        phone = row["phone"]
        if phone and phone in all_phones and all_phones[phone] != key:
            review.append({**row, "reason": "shared_phone_manual_review"})
    def save(name, columns, records):
        with (output/name).open("w", encoding="utf-8-sig", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(records)
    save("contacts_master.csv", FIELDS, list(master.values()))
    save("review_required.csv", (*FIELDS, "reason"), review)
    save("import_log.csv", ("source_file", "source_rows"), import_log)
    result = {"source_rows": rows_read, "master_rows": len(master), "review_rows": len(review),
              "source_files": len(paths), "synthetic_demo_only": True,
              "policy": "Only exact valid email matches are auto-merged; conflicts are flagged, not silently discarded."}
    (output/"audit.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("csv", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    print(json.dumps(consolidate(a.csv, a.out), indent=2))
