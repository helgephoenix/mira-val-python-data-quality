# Invoice CSV Reconciliation — Synthetic Pilot

This is a **validation-only** Python 3.12+ command-line prototype for a small paid pilot. It is an independently developed **synthetic portfolio example, not prior client work** and not an OCR/PDF parser or bookkeeping service.

## Example

```powershell
py -3 -B invoice_reconcile.py fictional_invoices.csv --out results
py -3 -B -m unittest -v test_invoice_reconcile
```

Input UTF-8 CSV requires `invoice_id,invoice_date,currency,subtotal,tax,total`. It checks duplicate IDs, ISO dates, 3-letter currency codes, exact decimal cents, non-negative amounts and whether subtotal + tax equals total. The initial fixed-scope limits are **500 rows, 20 columns, 1 MB**. Negative credit notes, OCR, tax advice, complex joins and financial certification are excluded.

The input file is **never altered**. Outputs: `issues.csv` (row number and issue code only) and `summary.json` (counts and hashes). No raw invoice content is copied to either report. A nonzero exit indicates review is required or input was rejected. All examples are fictional. Output files belong in an isolated folder and require human review.

## Small paid pilot scope

Agree a client-authorized export format, maximum row/column counts, an exact three-point acceptance checklist, funding, deadline and handling instructions *before* touching any real customer data. Verify buyer and account rules before offering or bidding. No customer data should be sent through public GitHub issues. Contact: miravaloff@gmail.com.

**Status:** source and synthetic QA only; no paying client, no live deployment, no extraction of real invoice PDFs.
