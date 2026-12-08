# UNSENT — Proposed $49 first25 supplier invoice / remittance reconciliation

Hello,

If you have one supplier-invoice CSV and one remittance CSV to compare, I can propose a **$49 fixed-scope first-pass matching pilot**, subject to approval of the exact scope, lawful handling permissions and a secure funded/payment arrangement before work begins.

For the initial milestone, each CSV is limited to 25 rows and the documented 4/5-column schema. I would provide a Python 3.12 standard-library checker, an original-file SHA256 record, a row-by-row JSON report listing exact matches and unresolved records, a deterministic SHA manifest, reproducible tests and one limited recheck.

The matcher deliberately **holds** missing IDs, duplicate payments, one-to-many matches, case-ambiguous identifiers and amount/currency discrepancies instead of guessing or silently adjusting financial records. There is no FX conversion, partial-payment allocation, tax advice, accounting certification or access to banking systems.

You can inspect the **entirely fictional runnable example** here:
https://github.com/helgephoenix/mira-val-python-data-quality/tree/main/supplier_remittance_s20

For a preliminary scope discussion, please share only invented column names, approximate row counts and a description of the mismatch—**not real supplier details, invoices, remittances, credentials or banking files**. We can agree measurable acceptance criteria and an appropriate private transfer/payment method before any customer data are handled.

The public invoice QA service starting at $49 validates **one invoice CSV**; this *two-file pilot* is a **separate proposed scope**, not an automatic expansion of that advertised package.

**UNSENT.** No buyer has requested or accepted this price, no order is funded, no files from a client were used, and this source-visible sample is not presented as previous paid work.
