# S20 — Supplier Invoice CSV ↔ Remittance CSV (Fictional First25 Pilot)

**Status:** independent, synthetic-only portfolio demonstration, **not a paid customer engagement**. Two fictional input CSV files, exact conservative cross-file matching, post-match row-level HOLD audit and SHA256. Python 3.12 standard library only: no internet, paid API, model calls, spreadsheets/macros, credentials, buyer data, wallet or automated communication.

**First-party source URL:** https://github.com/helgephoenix/mira-val-python-data-quality/tree/main/supplier_remittance_s20

**Distinct from existing portfolio:** [Invoice reconciliation](../invoice_reconciliation_pilot/README.md) validates date/currency/arithmetic *inside a single invoice CSV*; [C06 schema diff](../csv_schema_diff_c06/README.md) compares schema evolution. **This S20 example matches two separate records sets** by exact \`(supplier_id, invoice_id)\` and flags unpaired, duplicate, ambiguous, invalid, cross-currency or amount-different rows without trying to fix them.

## The only two invented input CSVs

| File | Exact columns | Fictional sample rows | SHA256 |
| --- | --- | ---: | --- |
| \`FICTIONAL_SUPPLIER_INVOICES.csv\` | \`supplier_id,invoice_id,currency,invoice_amount\` | 14 | \`fe03c69b9554973f2355ed3ad62ff9b8a31b9561e949cb6695e9b09e5593881d\` |
| \`FICTIONAL_REMITTANCES.csv\` | \`remittance_id,supplier_id,invoice_id,currency,paid_amount\` | 13 | \`97c38196bbf666512bcb0ea044e3cbb003030e8a6f1a4c4135bcfaa92e2b91e9\` |

These are intentionally small, independent invented rows; **no supplier or banking data have been imported**. Both original files stay byte-exact. No third CSV input is used; generated artifacts are JSON to avoid ambiguous spreadsheet imports.

## Exact offline commands — Windows Python 3.12

From this folder:

```powershell
py -3.12 -B -m unittest -v test_match_remittance
py -3.12 -B match_remittance.py FICTIONAL_SUPPLIER_INVOICES.csv FICTIONAL_REMITTANCES.csv --out example_output
py -3.12 -B match_remittance.py FICTIONAL_SUPPLIER_INVOICES.csv FICTIONAL_REMITTANCES.csv --out example_output --verify
```

Expected exit codes: the first command finishes with 78 passing tests; the second **exits 1** because deliberate fictional mismatches require review; the final \`--verify\` **exits 0** when reports match the two originals and manifest byte-for-byte. The published \`S20_RECONCILIATION.json\` and \`S20_SHA256_MANIFEST.json\` in this folder are the checked reference outputs; using \`--out . --verify\` verifies them directly. All JSON output is stable and has no clock field.

The reference report contains **14 invoice rows, 13 remittance rows, 4 exactly matched pairs, 10 held invoice rows, and 9 held remittance rows**. Holds include missing payments, orphan payments, duplicate invoice keys, duplicate remittance keys, casefold-ambiguous IDs, a missing ID, a bad amount, a currency difference and a one-cent amount difference. A \`HOLD\` is a request for human review, **not an allegation of bookkeeping wrongdoing**. Only CSV **line numbers** and controlled reason codes appear in generated JSON—never supplier IDs, invoice numbers, remittance IDs or monetary values.

## Matching policy — no guessing

1. Enforce exact headers, UTF-8, max **25 rows per file**, max 64 KiB each, fixed 4/5 columns; reject malformed/extra columns and embedded CSV newlines.
2. Allow only 1–32 ASCII identifier characters from letters/numbers/underscore/dot/hyphen; **case-sensitive exact** supplier and invoice IDs. Differing spellings that collide under casefold are \`HOLD_AMBIGUOUS_ID\`, never silently converted.
3. Match only one invoice to one remittance with the same exact supplier and invoice IDs, same three-letter currency and same positive two-decimal amount. Detect duplicate remittance IDs, duplicate invoice keys and multiple remittances; do **not** aggregate partial or split payments.
4. Unknown/missing/orphan IDs, invalid currencies/amounts, mismatched currency or amount and invalid counterparts receive controlled row-level \`HOLD_*\` codes with the original input line number. No fuzzy matching, FX conversion, payment approval or automatic correction.
5. The script writes \`S20_RECONCILIATION.json\` and \`S20_SHA256_MANIFEST.json\`. Both source-file and report SHA256 hashes are verified. No copied source-cell values, no timestamps or personalized records in output; the originals are never overwritten.

## Proposed fixed-scope USD $49 pilot — not an existing accepted order

The public site advertises **invoice CSV QA from $49 for one invoice CSV**. This **separate proposed two-file match** is **not automatically included in that offer**. A $49 quote *could be offered*, only after a buyer approves the following independently bounded two-file scope in writing, approves a secure funded/payment arrangement, and provides lawful handling authority:

- **Input:** one authorized supplier-invoice CSV and one authorized remittance CSV; max 25 rows each and exactly the listed 4/5 headers; use fictional headings only in public enquiries.
- **Deliverable:** the original bytes intact, a deterministic row-level reconciliation JSON, SHA256 input/report manifest, a runnable Python stdlib script, acceptance test evidence and one limited recheck of the same schema.
- **Not included:** split/partial payments, one-to-many settlements, foreign-exchange conversion, VAT/tax advice, credit notes, OCR/PDF, payee verification, automated transfers, regulatory guarantees, hidden data repairs or remote financial-system access.

**Acceptance criteria:** (1) both input SHA256 unchanged, no source rows lost or rewritten; (2) all input row numbers represented, 4 exact example pairs and 19 held rows reported correctly with explicit reasons, with no silent ID merges or amount rounding; (3) the JSON report and SHA manifest are deterministically reproducible, \`--verify\` passes and the Python suite has 78 independent cases; (4) acceptance requires human review of any holds. Real client data **must not** be sent via GitHub issues or email before written instructions and secure handling are arranged.

This pack is a source-visible **self-initiated synthetic demonstration**. No real buyer enquiry, prior paid project, funded milestone, billable order, email delivery or payment is represented here. Contact for a new non-confidential quote: miravaloff@gmail.com.

**Source-bound owner task SHA256:** \`42eab272a16111e16f501572de4dfe90456aefb8b643b5eaadb1d93b5ec3eb46\`.
