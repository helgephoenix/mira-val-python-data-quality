# USD 29 CSV import rescue — customer intake checklist

**Fixed-scope service offer, not an accepted order or evidence of past paid work.** This folder contains a new, offline Python 3.12 metadata checker and fictional example. It does not collect source CSV files, accept payments, book work or process customer records. Human approval is always required.

## What to tell us before requesting a quote

1. **One input file:** one client-authorized UTF-8 CSV with **1–500 data rows, 1–20 columns**. Share only approximate counts and a **fully fictional or redacted five-row sample** initially. Keep any real file private until handling permissions and a secure agreement are in place.
2. **Target importer:** specify the name of the software, required column names, separators/date formats, and an error message **with passwords and customer content removed**. We do not request login access.
3. **Choose exactly one fixed-scope job:** either diagnose **one reproducible CSV import error** or apply **one or two specifically agreed cleanup/validation rules**. More files, rows, columns, rules or system access require a separate quote.
4. **Choose the output:** corrected CSV *or* validation findings, untouched original, brief before/after row counts, a runnable Python 3 standard-library check and **one revision** against written acceptance criteria. No direct import into a customer's live system.
5. **Define acceptance:** exact expected header/layout, count, rule/error resolved, and a requested turnaround (not automatically guaranteed).
6. **Approve before work:** confirm the written scope, permitted storage/handling, final $29 price (if within this scope), deadline, and **funded milestone or mutually agreed secure payment arrangement before any real work starts**. No payment is taken or validated by this tool.

**Not included:** manual entry of hundreds of records, proprietary Excel macros, complex joins, sensitive customer records, scraping, CRM login, paid APIs, or guarantees about an unspecified import target.

## Run the offline metadata gate

From this directory on Windows with Python 3.12:

```powershell
python -B validate_intake.py example_metadata.json
python -B -m unittest -v test_validate_intake.py
```

The example is intentionally **synthetic** and should print `READY_FOR_HUMAN_QUOTE_NOT_AN_ORDER`. That means the *metadata* is fit for a human quote discussion, **not** that a buyer was verified, booked, funded, or that work may start. The checker returns `work_may_start=false` even if supplied booleans claim written approval or secure payment. No raw fields or values are echoed.

The validator accepts only explicit metadata counts, categorical flags and booleans. Any unexpected key, customer data, credentials, live login requirement or paid API request is rejected or held. It makes no network requests and writes no reports or files. It is not a DLP or payment-verification service.

To request a scope review, use the public [Mira Val GitHub enquiry form](https://github.com/helgephoenix/mira-val-python-data-quality/issues/new?template=paid_pilot_enquiry.yml) with **metadata only**, or send a private initial quote email to **miravaloff@gmail.com** with no actual customer file attached. Public GitHub issues are public: do **not** include credentials, real customer rows, addresses, identifiers or proprietary data.

See [complete $29 offer terms](../PAID_PILOTS.md#entry-level-paid-pilot--usd-29). No prior employment or client revenue is implied.
