# C08 — 10-product catalog QA / optional first milestone

**UNSENT — SYNTHETIC SAMPLE ONLY; NO NAMED BUYER, CLIENT ORDER OR PAYMENT.**

**Outcome.** Review a fixed sample of **10** buyer-authorized catalogue records for SKU uniqueness, description and price/currency consistency, permitted image file references, documented commercial image-use rights, and stock formatting. Return a deterministic audit and a staging-only HTML listing-card proof. This document and the included public fixture use **only fictional data**.

**Input contract.** One buyer-authorized UTF-8 CSV with the exact nine agreed columns: `sku,title,description,price,currency,image_file,rights_status,image_reuse_allowed,stock`. Agree the real SKU namespace and rights documentation privately; the published runnable example accepts only `SYN-###` identifiers and synthetic image filenames. No personally identifiable information, credentials, buyer photographs or scraped descriptions are part of the demo.

**Acceptance matrix.**

1. **Schema and count:** exactly 10 accepted synthetic input rows, original SHA-256 retained, no silent row deletion or modification; each flagged exception carries row and issue code.
2. **SKU and image safety:** duplicate SKU and prohibited image reuse **HOLD all affected rows**. Rights not independently documented **HOLD**; no image upload, reuse, publication or inferred buyer license.
3. **Commercial fields:** prices parsed with exact decimal arithmetic and emitted with two decimal places; USD/EUR/GBP uppercased, **no FX conversion or guessed pricing**. Invalid or ambiguous values **HOLD**.
4. **Preview deliverables:** `audit.csv`, `preview.csv`, `summary.json` and **one** `listing_card.html` showing a deliberately fictional safe product with original geometric SVG placeholder. Summary hashes must match actual output bytes. HTML is **not import-ready and not published to a store**.
5. **Handoff:** reproduce the Python 3.12 stdlib checks and findings, confirm explicit exceptions, deliver one buyer-approved recheck within the agreed limits. No production modification or implied zero-defect promise.

**Optional first milestone: USD 49 fixed**, covering exactly 10 authorized catalogue rows, five checks above, one local HTML proof, an audit report and one recheck after buyer corrections. Indicative, **not an accepted price or award**. Start only after **written permission** for each source and image, explicit scope and image ownership/license verification, agreed staging boundary, secure handling and a **funded milestone** or equivalent protected payment agreement. Any CMS upload, visual retouching, commercial image acquisition, localization beyond simple currency formatting, image license procurement, bulk conversion, Shopify integration or source-website scraping is excluded and separately priced.

**No guarantee:** the pilot does not guarantee import success, image licensing, error-free prices, store conversion, legal compliance or real-world rights verification. Declared `DEMO_ORIGINAL` means fictional fixture ownership **only**, not third-party image rights. If real rights are absent, do not use that image. No external buyer was contacted, no real product source was used, no bid was sent, and no funding was confirmed.

**Commercial state:** `HOLD_RIGHTS_AND_ACCOUNT_ELIGIBILITY_UNVERIFIED`; all outreach reserved for an independently authorized channel. This is a new illustrative quality-control sample, **not previous paid client work**.
