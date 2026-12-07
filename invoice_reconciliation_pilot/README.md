# Invoice CSV Reconciliation — Synthetic Pilot

**Indicative buyer offer: from USD 49 for one authorized invoice CSV validation only.** This is a public synthetic demonstration and a starting quote, not an accepted order, a fixed invoice-to-Excel data-entry agreement, a verified customer, or confirmation of any payment. Buyer-specific acceptance, secure data handling and payment arrangements must be approved in writing before real work.

This is a **validation-only** Python 3.12+ command-line prototype for a small paid pilot. It is an independently developed **synthetic portfolio example, not prior client work** and not an OCR/PDF parser or bookkeeping service.

## Example

```powershell
py -3 -B invoice_reconcile.py fictional_invoices.csv --out results
py -3 -B -m unittest -v test_invoice_reconcile
```

Input UTF-8 CSV requires `invoice_id,invoice_date,currency,subtotal,tax,total`. It checks duplicate IDs, ISO dates, 3-letter currency codes, exact decimal cents, non-negative amounts and whether subtotal + tax equals total. The initial fixed-scope limits are **500 rows, 20 columns, 1 MB**. Negative credit notes, OCR, tax advice, complex joins and financial certification are excluded.

The input file is **never altered**. Outputs: `issues.csv` (row number and issue code only) and `summary.json` (counts and hashes). No raw invoice content is copied to either report. A nonzero exit indicates review is required or input was rejected. All examples are fictional. Output files belong in an isolated folder and require human review.

## Small paid pilot scope

Agree a client-authorized export format, maximum row/column counts, the exact three-point acceptance checklist below, funding, deadline and handling instructions *before* touching any real customer data.

1. **Invoice acceptance gate 1 — agreed input contract:** the buyer approves one UTF-8 invoice CSV (up to 500 rows, 20 columns, 1 MB) with the exact six required headers and documents permitted handling. Unsupported inputs are reported as HOLD without edits.
2. **Invoice acceptance gate 2 — repeatable validation evidence:** the untouched input SHA-256 remains identical; the buyer receives `issues.csv` containing only row numbers and issue codes, and `summary.json` whose issue counts and `issues_csv_sha256` match the report. Duplicates, dates, currency shape and exact decimal subtotal/tax/total arithmetic are checked, not silently corrected.
3. **Invoice acceptance gate 3 — review and delivery:** the buyer receives a reproducible Python 3.12 standard-library command, the two report files and one agreed recheck after buyer-provided edits. A report of genuine discrepancies is an acceptable delivery; zero errors, tax correctness, successful import and payment outcomes are **not guaranteed**. Written acceptance criteria and payment terms are required before execution.

Verify buyer and account rules before offering or bidding. No customer data should be sent through public GitHub issues. Contact: miravaloff@gmail.com.

**Status:** source and synthetic QA only; no paying client, no live deployment, no extraction of real invoice PDFs.
