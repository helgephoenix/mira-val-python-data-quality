# Mail-to-Sheet Pilot — offline .eml to Excel-ready CSV

**A working synthetic portfolio example by Mira Val.** This is a self-initiated technical demonstration, **not** a completed paid customer deployment and **not** an email inbox connector.

Convert exported RFC 5322 .eml messages into a reviewable CSV table and a separate JSON audit report with no SaaS subscription, external API, cloud upload, or AI inference. Python 3.12 standard library only.

## What it does

- Parses email structure: dates and timezones, UTF-8, plain text, HTML fallback, attachments (flagged, **never extracted**).
- Classifies messages using transparent keyword rules: billing, support, sales, or general; high/normal priority.
- Finds repeated Message-ID values, skips duplicates, flags conflicting bodies sharing the same Message-ID.
- Converts to UTF-8 with BOM for Excel, neutralizing formula-like text that begins with =, +, -, or @.
- Produces stable case IDs and pseudonymized sender references. A user-controlled private key can make sender references consistent across runs; otherwise a fresh random key is used each run.
- **Privacy-by-default:** subject and body excerpt are omitted. To include them, explicitly use both --include-text and --ack-sensitive-data. Common phone/email patterns are redacted, **but this is NOT complete PII removal**.
- Refuses symlink inputs, oversized files, invalid output-path collisions, and oversized message batches.
- Outputs a separate aggregate JSON audit with scanned/exported counts, duplicates, conflicts, review flags.

## Quick start (Windows PowerShell)

    cd mail_sheet_pilot
    python -m unittest -q test_mail_sheet
    python generate_synthetic.py --out synthetic-input --count 12
    python mail_sheet.py synthetic-input --csv sample.csv --audit sample-audit.json

Optional locally approved text fields:

    python mail_sheet.py synthetic-input --csv sample-with-text.csv --audit sample-with-text-audit.json --include-text --ack-sensitive-data

To reuse sender-reference pseudonyms across runs, create a **private, random 32-byte secret file**, keep it outside the repository, and supply --secret-file C:\private\email-sheet.key. Never commit a real key, real customer messages, or their exports.

## Output columns

| Column | Purpose |
|---|---|
| case_id | SHA-256-derived identifier; not an email address |
| received_utc | Date normalized to UTC; missing/invalid dates flagged |
| sender_ref | HMAC pseudonym (not raw sender email) |
| category | Basic offline rules; should be human-reviewed |
| priority | Rules-based normal/high |
| has_attachment | yes/no; attachment bytes are not extracted |
| body_chars | Length of extracted text |
| subject | omitted by default |
| excerpt | omitted by default |
| review_flags | missing date/sender/body, attachment flags |

The JSON audit omits filenames, raw sender names, addresses, email bodies, and credentials.

## Scope / limits

- Only a folder of .eml files; this does not log in to Gmail, Outlook, IMAP, Slack, or WhatsApp.
- No attachment export, OCR, automatic CRM writes, AI API calls, or responses sent.
- Priority and categories are keyword heuristics, not a trained AI model.
- Distinct emails can be merged when they wrongly share a Message-ID; the audit flags this for review.
- Text-enabled exports must be inspected for sensitive information; regex redaction is not a guarantee.
- All included examples use example.test fictional data. Never feed customer data into public demos.
- The source messages are not modified or deleted. Only explicitly named output files are replaced.

## Commercial pilot scope

An appropriate first milestone is a **small paid sample batch**, scoped and funded through an authorized channel. Agree on a field map, permissions, sample volume, acceptance criteria, exception-review process, privacy controls, and handoff. Production inbox integrations, cloud storage, access management, and regulatory obligations are **out of scope**.

**Proof:** unit tests and a 300-email synthetic batch, with aggregate audit and SHA-256 results documented in ACCEPTANCE.json. This does not prove customer accuracy, prior paying clients, or production readiness.
