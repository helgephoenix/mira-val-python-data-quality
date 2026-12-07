# C09 — $29/$49 landing conversion offer-contract QA

**Original offline Python 3.12 stdlib module; synthetic, independent portfolio sample, not a client engagement, advertising performance test, or sender.**

### What actually changed

A live, read-only GET of Mira Val's [public GitHub Pages landing](https://helgephoenix.github.io/mira-val-python-data-quality/) returned HTTP 200 on 7 December 2026. A separate verified source readback for Surface B A18/A20 found no funded buyer and no verified account-specific eligibility. Both public example links and READMEs also returned HTTP 200.

Three buyer-facing defects were documented in the **invoice $49** service card: (1) no direct proof-of-work link from the paid offer, though the sample existed elsewhere on the page; (2) absent **1 MB** size cap despite the documented invoice pilot limit; (3) email CTA subject not explicit about **USD 49**. The C09 patch corrects the card and synchronizes the invoice README's indicative rate. It does **not** claim any external customer has clicked, paid, received email or accepted the quote.

### Files

- [Executable local static offer-link guard](offer_link_guard.py), with a strictly fictional [two-offer contract](offer_contract.json).
- [Original 44-test regression suite](test_offer_link_guard.py) for price, scope, source proof, CTA email subject, sign-in/public-data/funding disclaimers and negative mutations.
- [Five objective buyer acceptance checks](C09_FIVE_ACCEPTANCE_CHECKS.md) and [exact 120-word UNSENT two-option quote](C09_UNSENT_QUOTE_120_WORDS.txt).
- [Deterministic ten-gate matrix](demo_output/acceptance_matrix.csv) and [SHA-256 summary](demo_output/summary.json) from local source inspection.

### Reproduce

Run from the *repository root* on Windows Python 3.12:

```powershell
python -B -m unittest -v conversion_offer_guard_c09.test_offer_link_guard
python -B conversion_offer_guard_c09/offer_link_guard.py --repo-root . --out c09_run
```

The Python source does not open URLs, send emails, query a browser, inspect any customer file, accept payment, log in or modify the site. It parses only four allowlisted local source files, including its synthetic contract. `STATIC_CONVERSION_GATES_PASS` (exit 0) means **local copy consistency only**; `HOLD_CONVERSION_COPY_DRIFT` (exit 1) means one or more CTA assertions failed; invalid/missing local inputs return `HOLD` (exit 2). A success is not proof of deliverability, consumer conversion, account eligibility or a paid customer.

The module reads the landing/source README files without modification, and emits **ten** static acceptance rows: 5 for CSV $29 and 5 for invoice $49, plus SHA-256 reproducibility evidence. Its HTML parser is a bounded documentation quality checker, **not a security scanner, web accessibility certification or web-browser test**.

### Proof integrity and constraints

Source bound to GitHub public `main` commit `4b66e9774d878003c039cd53e287ff08052119fc`, six SHA-pinned A18/A20 local files and independent live GET evidence. Initial actual page source and both example URLs returned HTTP 200; **not** a verified lead, payment or delivery. GitHub public quote issues require sign-in, email deliverability is unknown. A20 signed-in proof is from a **different project**, with 0/6 bids and pending profile tasks; exact paid or free contact permission on the relevant target and global old-UNKNOWN exclusion remain unverified. Therefore any external contact stays **HOLD** pending independent Acer RIGHT authorization.

This C09 owner job SHA256 `88bb24cde5e9c24c6701c7020938516eb4089569473dbba22ae5480a4f410e37` is an externally supplied reference, **not** an attested local file of that digest. No old UNKNOWN replay, new browser tabs, customer data, paid APIs, outbound messages or fabricated provider ACK/funding.
