# 20-row synthetic sales MIS quality gate — Python 3.12 stdlib

**Fictional demo; not a client's data, an awarded project, a generated Excel dashboard, or a payment claim.**

An original small example of the first validation step before building Excel Power Query / MIS charts. It detects transaction-key duplicates, ambiguous date formats, mixed USD/EUR numeric conventions, blank fields, negative sales needing a refund policy and header/schema drift. The original source is unchanged; every input row gets a line-numbered proposed changes/issue log. **Any HOLD blocks creation of a clean master CSV.** No web scraping, external requests or third-party packages.

### Files and behavior

- [Executable Python 3.12 stdlib checker](a59_sales_mis_preflight.py)
- [20 deliberately messy fictional sales rows](sales_20_holds.csv): **12 PASS, 8 HOLD**; generates `row_level_diff.json` but **no** `clean_master.csv`.
- [20 separately reviewed *fictional* sales rows](sales_20_reviewed_fictional.csv): **20 PASS, 0 HOLD**; generates `row_level_diff.json` and `clean_master.csv`. The reviewed file is another synthetic test input, not a customer's approved correction.

The issue log names each source CSV line and shows original field values versus *proposed* values. Dates such as `03/04/2026`, currency values such as `1,234` and duplicate transaction IDs are **not silently guessed or dropped**. No currency conversion is attempted.

### Run locally (no login or libraries)

```powershell
py -3.12 a59_sales_mis_preflight.py --input sales_20_holds.csv --out hold_report
# Exit 1 = expected fail-closed HOLD; no clean_master.csv is emitted.
py -3.12 a59_sales_mis_preflight.py --input sales_20_reviewed_fictional.csv --out clean_report
# Exit 0 = all synthetic rows pass, clean_master.csv emitted.
```

Output folders are *create-only* and the 20-row input CSV bytes are never overwritten. This demo caps input at 25 rows / 24 KB; it is **not** a production-scale MIS, workbook, dashboard, invoice auditor or approved transformation of real records. The private release tests on Windows Python 3.12 ran **60 independently named tests twice (60/60 and 60/60 PASS)** after a deterministic ZIP extraction; the GitHub Python source and fictional inputs are the public, non-private parts of that release.

### First paid pilot: a scoped $49 validation milestone

For a buyer who chooses to contact us, an **optional first $49 fixed pilot** could check up to **100 rows / 8 fields** of one *authorized* export. Agreed deliverables: unchanged original, a row-level issue/changes report, schema/dedup/format checks and an acceptance checklist. **A refreshable Excel MIS dashboard, VBA or Power Query automation and broader cleaning would be separately scoped and priced.** This is our offer, not an advertised buyer budget, booking, or claim of a funded milestone.

[**Request a written quote without a GitHub account**](mailto:miravaloff@gmail.com?subject=Mira%20Val%20%E2%80%94%20%2449%20sales%20CSV%20%2F%20MIS%20preflight%20enquiry&body=Excel%20version%20or%20CSV%20importer%3A%0AApproximate%20row%20%2F%20column%20count%3A%0ADate%20and%20currency%20conventions%3A%0AUnique%20sale%20%2F%20transaction%20key%20(if%20known)%3A%0AExpected%20MIS%20output%20(if%20known)%3A%0ADeadline%20and%20budget%20(optional)%3A%0ANo%20real%20records%2C%20credentials%2C%20or%20customer%20data%20in%20initial%20enquiry.) — opens an addressed **UNSENT** email in the visitor's email application. The visitor reviews and chooses whether to send. Do not send sensitive records, private invoices or credentials in an initial enquiry. We agree scope, access and protected funding **before** real-data work.

[Other Mira Val scoped pilots and privacy constraints](../../PAID_PILOTS.md).

**Source-bound internal A59 job SHA-256:** `bd7be40558bb1ac39952002bd4a0468e3c9ce243a1bf5586d1ddd50e6684b72a`. No client messages sent from this demo.
