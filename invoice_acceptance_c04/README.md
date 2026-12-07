# C04 — fictional invoice-to-Excel data acceptance sample

**Self-created portfolio demonstration, not a buyer project, previous paid work, an approved contract or a funded milestone.** This is an offline **CSV validator**. It does **not** enter invoice data from PDFs or scans, use OCR, generate an Excel `.xlsx` workbook, connect to an accounting platform, check invoice authenticity, determine tax correctness or give bookkeeping advice.

## Provenance and technical scope

- Source-bound to the publicly verified Mira Val repository commit `23f6cbf66537c8c678bb340ef06132d924af0d2f` (pre-C04 baseline), with existing invoice parser Git blob SHA-1 `2cc60ce96f43fd8e0d285547f315e8091bd9ac1c`. New code is **independent**, not a hidden alteration to that parser.
- Existing invoice work and offer: [synthetic invoice reconciliation pilot](../invoice_reconciliation_pilot/README.md) and [public paid pilot menu](../PAID_PILOTS.md#invoice-csv-reconciliation-pilot--from-usd-49). The older example permits more rows under a separately negotiated scope; this C04 demo deliberately checks **exactly 10 fictional rows and six exact columns**.
- Python **3.12 standard library only**. All source IDs are generated and prefixed `FICT-`. The input is UTF-8 CSV, <=64 KiB, with exactly `invoice_id,invoice_date,currency,subtotal,tax,total`.
- Allowed currency values for this demo only: `USD`, `EUR`, `GBP`, `CHF`. Other ISO codes require a revised *agreed* contract. Dates are ISO `YYYY-MM-DD` and calendar-checked; money must be nonnegative and have at most two decimal places. Decimal arithmetic is exact, with no automatic correction or FX conversion.

## Run locally

From the `invoice_acceptance_c04` directory:

```powershell
python -B -m unittest -v test_invoice_acceptance
python -B invoice_acceptance.py fictional_ten_invoices.csv --out example_output
```

The example intentionally **finds six discrepancies**, so its expected CLI exit code is **1** (review required). A completely corrected synthetic input returns 0. Unrecognized headers, non-fictitious IDs, unexpected row counts, source file errors, sensitive-looking cells and formula-like input yield HOLD / exit 2. Reports are `issues.csv` (CSV line, gate and code **only**) and `summary.json` (aggregate counts, gate outcomes and source/output SHA-256). Source is not changed. Outputs contain no raw invoice IDs, dates, currency or monetary values.

### $49 fixed milestone: 10 records × five gates

This is a **proposed** fixed-price **USD 49**, validation-only milestone, requiring written scope approval, authorization to handle source files and a funded or mutually agreed secure payment arrangement. The demonstration uses **10 fabricated rows**, not any client invoices. The deliverable for a separately agreed buyer-approved ten-row CSV would be a row-number/code-only issue report, SHA-backed summary, explicit per-gate acceptance matrix, and one retest after buyer-provided corrections. A report that flags errors satisfies delivery; a zero-error result is **not** guaranteed.

| Gate | Operational acceptance criterion | Expected fictional result |
|---|---|---|
| G1_STRUCTURE | Exact 6-column header, 10 rows, UTF-8, max 64 KiB, no malformed/multiline rows | PASS |
| G2_REDACTION | `FICT-###` IDs; no unexpected personal fields, credential/email/URL patterns or formula-prefixed cells | PASS |
| G3_UNIQUE_ID | Duplicated invoice ID appears in report with row number, not its value | FAIL: 1 duplicate |
| G4_DATE_CURRENCY | Valid ISO calendar dates and one of 4 explicit demonstration currency codes | FAIL: 1 invalid date, 1 currency |
| G5_AMOUNT_RECONCILIATION | Numeric nonnegative subtotal/tax/total, maximum 2 decimal places; subtotal + tax = total | FAIL: 1 mismatch, 2 invalid subtotals |

See [10×5 per-record acceptance matrix](C04_ACCEPTANCE_MATRIX.csv) and [10-row fictional CSV](fictional_ten_invoices.csv). The expected aggregate is **10 rows, six issue codes, five gate outcomes, exit 1**. Buyer acceptance applies to delivery of the report and reproduced checks, not automatic changes to source data.

### Strict limits and redaction

No real invoice exports, client identifiers, customer or supplier names, emails, addresses, banking numbers, credentials or private invoice contents belong in this repository, tests, initial public enquiries, or assistant messages. The fixture refuses IDs without the fictional prefix, extra columns, formula-like cells, email/URL/secret patterns and large/malformed data. **This is a narrow synthetic-input guard, not a comprehensive DLP product.** Never use it to imply that real customer data are safe to publish. A real engagement requires private consent, secure storage, defined retention and deletion, an approved schema, explicit buyer acceptance and secure payment arrangements first.

### Explicit exclusions

Manual PDF-to-Excel transcription, scans/OCR, Excel formatting and `.xlsx` generation, 500-record processing, accounting or tax compliance, live system login, financial correctness guarantees, cross-file joins and personal-data processing are **not included** in this fixed C04 demo or the proposed USD 49 ten-row milestone.

**Commercial state:** no buyer verified for this specific 10-row validation scope, no outreach sent, no bid, no funded order, no assumed delivery deadline. See [unsent generic quote](C04_UNSENT_GENERIC_QUOTE.txt).
