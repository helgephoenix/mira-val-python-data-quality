# C10 — free fictional CSV quick audit (in-browser, no uploads)

**Public demo:** https://helgephoenix.github.io/mira-val-python-data-quality/csv-quick-audit/

This is new, original, deliberately constrained conversion-to-useful-sample work, not a customer deployment or completed funded order. The existing public [intake planner](../docs/intake/) is a scope enquiry form, [Mail-to-Sheet](../docs/mail-sheet-pilot/) previews fictional email export rows, and [Gumroad/Airtable](../docs/gumroad-airtable-demo/) previews a fixed synthetic import; none offers this exact bounded CSV paste-to-header/date/number/duplicate audit.

## Try it

1. Open the public demo. Read the prominent privacy boundary: **never paste real invoices, customer records, identifiers, secrets, or other sensitive material**.
2. Select **Load fictional sample**, then **Audit locally**.
3. See a deterministic, accessibility-labelled table of line numbers, issue codes, and generic explanations. **No source cell values are echoed.** Select **Clear input & results** to wipe the data from the interface.

The [six-row synthetic fixture](../docs/csv-quick-audit/synthetic_example.csv) intentionally demonstrates **five** findings: duplicate `SYN-001` IDs on two lines, an invalid leap-day date, an invalid amount, and an empty amount. This is a *sample exercise*; no actual file or URL is inspected by the in-browser audit.

## Input and issue contract

- Only **pasted fictional** CSV, at most **20 data rows** and **4,096 UTF-16 characters**; no file upload button or data import to a server. Required headers are `sku,date,amount` (case/space-insensitive, any order, exactly three columns).
- Every identifier must be an invented `SYN-###` value. Nonfictional IDs or unexpected columns trigger **global HOLD**, without quoting input. Duplicate demo IDs are reported against **all** conflicting lines.
- Dates must be real Gregorian ISO `YYYY-MM-DD` days between 2000 and 2099, including leap-year checks. Numbers must be strictly positive decimal values, up to 4 integral digits and at most two fractional digits, dot-decimal only; no exchange conversion or business validity guarantee.
- CSV parser understands standard quoted cells and doubled double quotes; rejects embedded newlines in quoted cells, malformed quoting and control characters. No silent edits, arbitrary CSV schema matching or automatic 'fix'.
- The original CSV remains in the current tab's textarea only. Page code has no network calls, cookies, analytics, service workers, local/session storage, third-party scripts or remote images. A Content Security Policy explicitly sets `connect-src 'none'`, `default-src 'none'`, `form-action 'none'` and scripts/styles limited to local same-origin assets.
- Following the explicit **optional** email or GitHub source link is a separate user-initiated navigation and uses the user's normal email client/browser. This does **not** make an email connection automatically.

## Commercial boundary

The visible optional **from USD 29** enquiry links to the existing public [CSV rescue input agreement](../csv_rescue_intake/README.md): one authorized CSV of up to 500 rows/20 columns, one reproducible import-format issue **or** two specifically agreed cleanup rules, original preserved, one recheck. This free 20-row demo **does not accept an actual customer dataset**, payments, orders or a job, and cannot guarantee successful imports, data correctness, delivery times, client uptake, or revenue. Written permission, precise scope and funded/protected agreed payment terms must precede any client work. No buyer messages were sent during C10.

## Reproduce native Windows tests

On Windows with Node.js 24 and Python 3.12:

```powershell
node --test csv_quick_audit_c10/test_quick_audit.cjs
python -B -m unittest -v test_site
```

The Python site check should run from `docs/`. The standalone C10 suite has **63 deterministic Node built-in tests**, covering full UI click simulation under an in-memory DOM, source privacy controls, accessibility labels, malformed/oversize CSV, date arithmetic and duplicate evidence, and the main landing CTA. GitHub CI runs the same native JS test module. The expected fixture yields 6 synthetic rows and 5 findings, no values disclosed.

Source pinned to public main commit `e3e7055b2a0995eef0e708117f0ae11e1de94f55`. The user-provided job SHA256 `8a4e31d22c86ebcc1de0a1ec685f56507ec7f704e332f4931ec00bbe302d1e9a` is an externally supplied reference, not a claimed local file signature.

**No client CSVs, credentials, buyer contact, paid APIs, new tabs, remote uploads, account access or old UNKNOWN sends.** Nothing in this sample implies paying clients.
