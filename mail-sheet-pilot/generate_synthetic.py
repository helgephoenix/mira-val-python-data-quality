#!/usr/bin/env python3
"""Create fictional .eml data only, never read or copy an inbox."""
import argparse
from datetime import datetime, timezone, timedelta
from email.message import EmailMessage
from pathlib import Path

TOPICS = (
    ("Urgent refund request", "Please check the refund. Our test invoice is INV-0042."),
    ("Question about pricing", "Could you provide an estimate for a trial import?"),
    ("Login bug", "Error when signing into the synthetic dashboard."),
    ("Order #TEST-148", "Can you check the test order? No live credentials involved."),
    ("Rechnung für Demo", "Bitte die Rechnung für das Testprojekt prüfen."),
    ("Питання про замовлення", "Підкажіть статус синтетичного замовлення."),
    ("=2+5", "+SUM(1,1) is a CSV injection test payload, not a formula."),
    ("Quick hello", "This is a fictional sample for local QA."),
)


def make_message(i: int) -> bytes:
    topic, body = TOPICS[i % len(TOPICS)]
    msg = EmailMessage()
    msg["From"] = f"Synthetic Customer {i % 19} <demo{i % 19}@example.test>"
    msg["To"] = "demo-operator@example.test"
    msg["Subject"] = topic
    msg["Date"] = (datetime(2026, 11, 29, tzinfo=timezone.utc) +
                   timedelta(minutes=i)).strftime("%a, %d %b %Y %H:%M:%S %z")
    msg["Message-ID"] = f"<synthetic-{i:05d}@example.test>"
    if i % 23 == 0:
        msg.set_content("HTML-only fallback not needed for production claims.")
        msg.add_alternative("<html><body><p>Invoice requested.</p><script>private()</script></body></html>", subtype="html")
    else:
        msg.set_content(body + f"\nTest email: synthetic-{i}@example.test phone +1 555 010 1234")
    if i % 31 == 0:
        msg.add_attachment(b"FAKE-BYTES", maintype="application", subtype="octet-stream",
                           filename="fake-synthetic-receipt.bin")
    return msg.as_bytes()


def build(out: Path, count: int) -> dict:
    if count <= 0 or count > 5000:
        raise ValueError("synthetic message count must be 1..5000")
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.eml"):
        # This output folder is dedicated to synthetic fixtures only.
        if old.name.startswith("synthetic_"):
            old.unlink()
    duplicates = 0
    for i in range(count):
        # Deliberately produce one exact duplicate for every 47th item.
        source = i - 1 if i and i % 47 == 0 else i
        if source != i:
            duplicates += 1
        raw = ((out / f"synthetic_{source:05d}.eml").read_bytes()
               if source != i else make_message(i))
        (out / f"synthetic_{i:05d}.eml").write_bytes(raw)
    return {"count": count, "duplicate_fixtures": duplicates,
            "fictional_only": True, "folder": str(out)}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--count", type=int, default=12)
    args = p.parse_args()
    print(build(args.out, args.count))


if __name__ == "__main__":
    main()
