# C11 — six-question safe CSV / invoice pilot scope planner

**Public static page (after verified GitHub Pages deployment):** https://helgephoenix.github.io/mira-val-python-data-quality/pilot-scope-intake/

This is a new, original, **no-backend local-only questionnaire**, not a completed customer commission, billing portal, hidden mailer, account sign-in or claim of sales. Unlike the pre-existing broad [privacy-first pilot planner](../docs/intake/), it captures a *specific, bounded six-field quote input contract*, and explicitly distinguishes **optional USD 29 CSV import rescue** from **optional USD 49 invoice CSV validation** while disclosing their different permitted deliverables.

## Six allowed non-sensitive requirements

1. **CSV column labels:** up to 20 **invented, generic** header names, e.g. `id,date,amount`, with no real rows, private schema details or secret names. ASCII identifier syntax only (up to 24 characters each), rejects duplicates, credentials-like names, `@`, formulas and HTML.
2. **Approximate row count:** integer **1–500**; no file upload, document, or sample row.
3. **Expected output:** row-number-only report, corrected CSV, or a JSON summary. `invoice49` explicitly **HOLD**s corrected-CSV requests: the invoice pilot is validation-only.
4. **Permissions:** an explicit self-attestation allowing discussion of generic metadata only. It is **not independent proof of source ownership, confidentiality rights or commercial authority**.
5. **Requested deadline:** a valid calendar date **today through 180 days**. A requested date does not guarantee delivery.
6. **Budget range:** below USD 29, USD 29–48, USD 49–98, USD 99+, or undecided. A known budget below the chosen pilot starting price produces **HOLD**. An undecided budget may request an indicative quote only, not authorize a purchase, price or payment.

The **seventh, optional interaction is deliberately separate**: a three-way radio choice defaults to **preview only**, or an explicit opt-in to a **USD 29 CSV** or **USD 49 invoice** *test-pilot inquiry*. Selecting one does not contact anyone. A valid metadata-only summary is shown locally. **Only after the visitor deliberately selects a paid option and prepares a valid draft** will a `mailto:` link appear; opening that link creates a draft in their own app and **does not send an email**. The visitor must decide separately whether to send it. Initially the form includes no actual customer contact information.

## Precise pilot boundaries

- **From USD 29 CSV import rescue:** a single authorized UTF-8 CSV up to 500 rows / 20 columns, one reproducible import-format issue **or** up to two specifically agreed cleanup rules, a corrected file **or** validation report, row-count audit, one limited recheck; no guarantee of successful import.
- **From USD 49 invoice CSV QA:** one authorized UTF-8 CSV up to 500 rows / 20 columns / **1 MB**, duplicate/date/currency/cent-accurate subtotal checks and a report. **No automatic invoice corrections**, OCR, tax advice, customer file collection, paid claim, or assured accounting accuracy.
- Both are *indicative, optional test-pilot starting scopes*; client-specific price, permissions, acceptance, schedule and protected funded milestone require **written agreement** before actual work.

## Privacy and accessibility design

Four same-origin static source files under `docs/pilot-scope-intake/`: [index.html](../docs/pilot-scope-intake/index.html), [logic.js](../docs/pilot-scope-intake/logic.js), [page.js](../docs/pilot-scope-intake/page.js) and [style.css](../docs/pilot-scope-intake/style.css). No third-party scripts, external stylesheets, images, analytics, tracking, cookies, browser storage, file chooser, backend, fetch/XHR/beacon/websocket, paid API, credentials, login or automatic email dispatch. Strict CSP `default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'none'; form-action 'none'; object-src 'none'; base-uri 'none'`. Form Enter is intercepted and never network-submits. Local draft output is `textContent`, not injected HTML; invalid input is not echoed.

Six explicit `label` associations; fieldset/legend for separate permission and pilot choice; keyboard controls, visible focus, live status announcement, error list and reduced-motion design. The explanatory footer distinguishes a prepared draft from an actual email send. Explicit links to GitHub source/docs and `mailto:` are independently user-initiated external navigations.

## Reproducible tests

Native Windows Node.js 24:

```powershell
node --test conversion_intake_c11/test_intake.cjs
```

**78 deterministic built-in tests**, covering schema boundaries, price and budget gating, impossible dates, safe summaries, quotes, explicit opt-in, page privacy headers, keyboard/accessibility markup, and simulated browser click/clear/no-email behavior. This suite is included in GitHub CI. Separately, the Surface A source-bound Windows Python 3.12 verifier checks current public HTTP 200 links, full legacy regression tests, stdout and SHA receipts. **Tests are demonstrations of behavior, not a usability certification or evidence of any real buyer interest.**

C11 original source is pinned to GitHub main `f5d9d3094e262407abf02d19b12fb190f2b5c801`. Source-bound owner job SHA256 `5547756ab6ab9257c0ce6fdb99d37704202a7393fc657ba0e768135616880e69` is an externally supplied reference, **not an attested local file hash**. No customer payments, paid APIs, account-gated sends, outbound contact, new tabs or old UNKNOWN replay.
