# C06 — synthetic two-CSV schema-diff acceptance package

**Original self-initiated portfolio sample. Not a customer job, verified buyer request, accepted order or funded payment.** Every input below is fictional. This example does not upload data, modify source files, connect to a real application, perform CSV import, repair schemas or guarantee that a buyer's real system will accept the result.

## What the buyer can inspect

- [Fictional before export](before.csv) (four invented order records).
- [Fictional after export](after.csv) (the same four invented records with schema drift).
- [Deterministic Python 3.12 standard-library CLI](schema_diff.py), including a strict two-file input gate.
- [40 independent regression tests](test_schema_diff.py) for source integrity, schema drift and data safety.
- [Exactly 120-word **UNSENT** nonbinding fixed-scope quote](C06_UNSENT_BUYER_QUOTE_120_WORDS.txt).
- The public [CSV QA](../csv_quality_pilot_v1/README.md), [invoice QA](../invoice_reconciliation_pilot/README.md) and [e-commerce QA](../ecommerce_card_c05/README.md) examples remain independent and synthetic. C06 is **not** a replay of earlier work.

## Run locally

Using Windows Python 3.12 in this directory:

```powershell
python -B -m unittest -v test_schema_diff.py
python -B schema_diff.py before.csv after.csv --out c06_example_out
```

The expected example exit code is **1** because the schema differences are intentional. The CLI returns **0** for two distinct CSV files with matching schemas and **2** for unsupported/rejected inputs. The output folder contains:

- `schema_diff.csv` with `change_type,column,before,after` (metadata only).
- `schema_diff.json` with sorted changes, row/column counts, added/removed/shared headers, source SHA-256, output SHA-256 and explicit zero-buyer/funding claims.

**Expected deterministic diff:**

| Change | Column | Before | After |
|---|---|---|---|
| ADDED | `channel` | — | TEXT |
| ADDED | `fulfillment_status` | — | TEXT |
| REMOVED | `status` | TEXT | — |
| TYPE_CHANGED | `total_usd` | DECIMAL | MIXED |

The after sample deliberately contains one fictional `unknown` text cell in a previously decimal column. **Actual cell values, row IDs and dates are not copied to reports.** Reports are stable across runs: no generation timestamp, no random IDs, no dependency/API calls. Differences are sorted for reproducibility.

## Input and safety contract

Only **two local regular UTF-8 CSVs** (UTF-8 BOM accepted), each at most **32 KiB, 20 data rows, 12 columns**, with lowercase ASCII snake-case headers, a required `order_id` column and invented `FICT-###` identifiers. Duplicate IDs/headers, ragged or multiline rows, invalid UTF-8, binary data, known sensitive header names and email/URL/credential/formula-like values fail closed with `HOLD`. Values are recognized as `FICTIONAL_ID`, `DATE`, `DECIMAL`, `TEXT`, `EMPTY` or `MIXED`; calendar-invalid ISO-style dates are rejected. The output highlights added/removed headers, common-column ordering, inferred-type or blank-count drift and row-count changes. Column names are exposed as *schema metadata*, not hidden.

**This is a narrow synthetic-data guard, not a general-purpose DLP/privacy scanner.** Never upload real customer CSVs, personal data or credentials to public issues, tests or ChatGPT. For future legitimate buyer work, agree permissions, a secure environment, data retention and payment terms separately. This sample's precise limits must not be quietly expanded or represented as a production readiness guarantee.

## Indicative fixed USD 59 buyer milestone (not funded)

Proposed scope: compare **two** buyer-authorized CSV export schemas under the limits above; report field changes, column order, inferred types, blank counts and row counts; deliver deterministic JSON/CSV metadata reports, hash receipts, command instructions and **one** correction-based recheck.

**Acceptance criteria:** (1) accepted input scope and verified source hashes; (2) deterministic schema-diff CSV and JSON with matching change counts; (3) reproducible Python 3.12 stdlib run and output SHA; (4) privacy-safe metadata-only outputs with no raw values. Genuine discrepancies are an accepted finding; schema equality, successful import, zero defects and correct accounting outcomes **are not guaranteed**. One **funded escrow milestone** or mutually agreed secure payment arrangement and written data-handling authorization are required *before* any real client work starts.

Out of scope: matching/merging customer rows, cleaning values, converting Excel/PDF, CRM access, databases, production integrations, tax checks, real payment processing, any paid API or external buyer outreach from this Surface A task.

**Commercial state:** generic quote is **UNSENT**; no buyer identity/eligibility was established for C06; no bids, customer files, escrow, earnings or real delivery claimed. Buyer outreach is reserved for Acer RIGHT.

### Provenance

Source pinned at git commit `ca6d4b93fb8e8b2fd26fbb57e3446f76d85a59d8`. The invoice README acceptance-documentation defect is independently fixed with three explicit criteria and a regression assertion. C06 owner job SHA-256 `fc9e1ffdb7d5882358a5133f1163db7ef00bb82feda3b49d3aa5fc4aec9e5c6f` is a supplied task identifier, **not** a claim that the owner provided a matching source file. Native Windows stdout and read-only SHA receipts are retained on the authorized Surface machine.
