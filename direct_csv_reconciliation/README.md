# Mira Val — offline order-event reconciliation

A small local command for inspecting bounded order/refund CSV exports. It converts a strict CSV to JSON, applies an in-memory reconciliation, and writes JSON, HTML and CSV results to a new private directory. No API credentials, model service, database, or n8n installation are needed.

## Run locally

Use Linux with OS-managed Python 3 and Node.js. The implementation uses POSIX directory/file-descriptor primitives and requires non-root execution: a user-owned private source directory (mode 0700), user-owned regular input/source files, and root-owned, non-user-writable runtime executables and ancestor directories. The command discovers Node using PATH and checks the resolved identity; supply PATH from known trusted system-managed locations. On a conventional Linux installation, for example:

    chmod 700 .
    PATH=/usr/bin:/bin /usr/bin/python3 -I -B mira_reconcile_csv.py --input demo-events.csv --out my-demo-result --kind synthetic-public-demo

Run this only in a dedicated directory containing this release's source files. Adjust the Python executable and Node directory to the actual trusted paths on your OS; the example is not a portable pin. Actual acceptance used OS-managed Python 3.12 and Node 22 on Linux. A Python program cannot protect against a malicious interpreter that has already started it. Runtime checks are not sandboxing or proof against root compromise.

For an authorized local export, place its CSV beside the source files and use its basename, a new output basename, and:

    PATH=/usr/bin:/bin /usr/bin/python3 -I -B mira_reconcile_csv.py --input orders.csv --out my-local-result --kind local-unverified

Only use data that you are authorized to process. No overwrite; the source directory must be private and the result directory is created privately. A missing COMPLETE.json or a HOLD is not an accepted complete result. The private stage is retained, including the input copy, so protect the entire output tree.

## Input and output contract

UTF-8 CSV, at most 1 MiB and 10,000 rows of events. Exactly once each of the five headers (order may vary): event_id,order_id,type,amount_cents,occurred_at. Strict quoting and row widths; missing, additional or repeated headers are rejected. IDs are ASCII letters, digits, underscore or hyphen, 1–60 characters; type is sale or refund. Valid amounts are positive exact integer cents within JavaScript safe integer range; no currency is inferred and no rounding/conversion occurs. Timestamps must be canonical UTC ISO 8601 with milliseconds, e.g. 2026-11-28T00:00:00.000Z. The core distinguishes accepted, duplicate, rejected and pending events, checks collisions/conflicting IDs and bounded aggregate arithmetic. The algorithm is intentionally in-memory with no persistence across files or executions; no promise of end-to-end exactly-once processing.

Outputs: converted-events.json, reconciliation.json, reconciliation-report.html, summary.csv, orders.csv, event-audit.csv, and COMPLETE.json. COMPLETE contains local output hashes and runtime identities. Do not share it or the private stage indiscriminately. COMPLETE_LOCAL_ONLY describes successful local artifact assembly, not clearance of rejected/pending events, client acceptance, or financial truth.

## Synthetic example

The included invented five-event fixture produces 3 accepted, 1 duplicate, 0 rejected, 1 pending, 2 orders and net 10,500 cents (currency unspecified). The hardened one-command implementation produced the same six output files byte-for-byte as its accepted predecessor in one local positive demonstration. This is a bounded local demonstration, not experience with client systems or a live deployment.

## Scoped pilot

For a possible offline pilot: agree on the CSV schema and up to 10 synthetic or explicitly authorized scenarios, expected outcomes, input limits and acceptance criteria in writing before any delivery or payment. The deliverable can be a reproducible local command and discrepancy report; no live-system integration, ongoing monitoring, financial certification or guaranteed production behavior is included. No buyer, funding or acceptance is implied.

Upstream event_qa.js core is from the public mira-val-python-data-quality repository, exact commit dcae842522feefe336b3591f919d9f39b8c030f6. The MIT notice is retained in LICENSE. MANIFEST.json lists SHA-256 values for the proposed source/documentation files. 
