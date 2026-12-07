# C05 — original synthetic e-commerce product-card QA fixture

**Independent, fictional portfolio sample.** No buyer commissioned this fixture. It is not a real storefront, accepted order, paid client reference, actual browser-run evidence or payment certification. It makes no store connection and never submits a checkout or transaction.

## What is included

- [Safe HTML product card](index.html) and [original local vector illustration](product-art.svg); source-controlled, standalone and offline. Opening the HTML file locally allows browser-native radio selection with arrow keys. This interactive behavior is **provided by HTML and local JavaScript**, but the automated Python tests verify **static markup and source guards**, not executed browser keyboard events.
- [Deliberately broken synthetic variant](synthetic_broken.html), only for negative QA. **Do not mistake it for production UI:** its nonfunctional checkout button is intentionally misconfigured and has no handler or payment integration.
- [Python 3.12 standard-library checker](validate_card.py), [45 regression tests](test_validate_card.py) and [six concise reproducible synthetic bug reports](synthetic_bug_reports.csv).
- The safe card shows a fictional notebook sleeve: list **$50.00**, sale **$40.00**, discount **20%**. Three native shade radio inputs have fictional stock **4 / 0 / 2**; the initially selected Sand option has zero stock. The preview action starts disabled and is only a local selection simulation if an in-stock shade is chosen. The checkout button stays disabled permanently.
- The artwork was created for this synthetic example as an original local SVG. The rights flags describe *this authored fixture*, not permission or verification to use a customer's images.

### Five QA gates and demo acceptance

| Gate | Objective offline acceptance rule | Expected result |
|---|---|---|
| 1. Keyboard and selection | Three native radio controls, one checked, label associations and JavaScript change listener | Safe fixture PASS |
| 2. Price and discount | Displayed USD cents, list $50.00, sale $40.00, exactly 20% markdown | Safe fixture PASS |
| 3. Accessible UI | Radio labels, image alt, readable stock announcement and button description | Safe fixture PASS |
| 4. Image rights and isolation | Original local SVG, rights flags, no remote URL, form or browser API calls | Safe fixture PASS |
| 5. Stock/checkout safety | Zero-stock preview disabled; local selection gate; checkout disabled for all variants | Safe fixture PASS |

**Negative-fixture proof:** six deliberate errors (two HIGH and four MEDIUM) are detected, with structured severity, expected/observed descriptions and reproduction steps. Expected safe CLI exit: **0**; broken CLI exit: **1**; invalid/missing local files: **2 HOLD**. The report is not a live site bug list.

### Run locally

From the `ecommerce_card_c05` directory, with Python 3.12:

```powershell
python -B -m unittest -v test_validate_card.py
python -B validate_card.py index.html --out ..\c05_clean_report
python -B validate_card.py synthetic_broken.html --out ..\c05_bug_report
```

The checker outputs `bugs.csv` with bug ID, severity, issue code, reproduction steps and expected-versus-synthetic-observed results, and `summary.json` with synthetic-only status and SHA-256 of source, local image and CSV report. It does not echo arbitrary input HTML. It accepts only local regular HTML and the explicitly named local vector file. Reports for the unsafe synthetic variant can be reproduced without any network use.

### Proposed buyer-facing milestone (indicative **USD 69**)

One **buyer-authorized static product-card markup QA** review for up to **three product variants, one locally supplied rights-cleared image, one list/sale price pair and one stock-selection gate**, reviewed against the five written criteria above. Deliver a source-bound validation report, **up to six reproducible findings** (zero findings is a valid result), severity and reproduction steps, plus **one recheck** after buyer-provided correction within an agreed schedule.

**Acceptance** is the delivery of the agreed five-gate matrix and reproducible evidence, not a guarantee of no defects. Exact environment, supported HTML/JS scope, image rights, delivery time, confidentiality, data handling and payment terms must be agreed in writing **before** real buyer work begins. This standalone demo **cannot** verify third-party image rights, full WCAG compliance or real keyboard behavior in a browser.

**Excluded:** real store connections, Shopify/Stripe/Razorpay, real or sandbox checkout, any payment, browser automation, buyer accounts, personal customer data, orders, stock databases, production fixes, security/pentest work, performance or cross-browser certification. This pilot is distinct from the existing larger [synthetic e-commerce QA portfolio](../ecommerce-qa-synthetic/README.md) and its $99 staging pilot.

**Commercial state:** no buyer or eligible outreach verified by C05, no bid or message sent, no funded contract or income asserted. The quoted USD 69 is an estimate, **not an accepted customer milestone**.

### Provenance

New original C05 sample was developed from Mira Val public repository HEAD `0461dee7e1c52af3f04fa43e075ce55e44ec8247` and reviewed against predecessor synthetic e-commerce README blob `bd28d7b9436953dac84874ea8f1fd6865f2e7735`. It does not edit or replay C04 or prior UNKNOWN sends. The provided C05 owner job SHA256 is a source-bound task identifier, not a claim that the owner supplied a matching local file.
