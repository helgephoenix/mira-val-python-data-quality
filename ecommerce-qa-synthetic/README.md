# E-commerce QA pilot — synthetic example

**A public, self-initiated portfolio sample. It is not a client delivery, a security assessment, or a test of any live website.** All storefront scenarios, orders, stock counts, payment callbacks, and defects are fictional. No company approved or commissioned this sample.

## Deliverables you can inspect

- [16 illustrative test cases](synthetic_test_matrix.csv) covering product variants, stock integrity, cart totals, checkout validation, keyboard/accessibility, and a *simulated* payment lifecycle.
- [6 sample bug reports](synthetic_bug_reports.csv) with case cross-references, priorities, reproduction steps and expected-vs-fictional-observed results.
- [Python validator](validate_sample.py) and [40 automated regression tests](test_sample_validator.py) checking the integrity and explicit synthetic labeling of these **portfolio files**, not a storefront.

Run offline using Windows Python 3.12:

```powershell
py -3.12 validate_sample.py .
py -3.12 -m unittest -v test_sample_validator.py
```

The local source verification on 7 December 2026 reported **16 sample cases, 6 sample bug reports, 251 data checks passed and 40 unit tests passed**. It did **not** call Razorpay, process payments, inspect an actual client site, or access client data. The automated test suite assesses only the synthetic fixtures and validator.

## Hire Mira Val for a real, scoped QA pilot

For a buyer-authorized staging build, a proposed paid pilot can cover:

1. One supported desktop browser plus an agreed mobile viewport; product discovery and variant behavior.
2. Cart total, quantity and availability invariants.
3. Address and checkout form validation; keyboard-focus accessibility checks.
4. Payment success, failure and retry **only in the client's approved sandbox**, with safe test credentials and written permission.
5. A prioritized test matrix, reproducible bug reports, screenshots where permitted and a short exit summary.

**Illustrative starting quote: $99 for a bounded pilot**, subject to confirming staging access, test accounts, supported devices, acceptance criteria, scope and deadline. This is a proposed service price, **not an accepted customer contract**. No real test work starts until the terms and payment arrangements are agreed.

**Enquiries:** [email miravaloff@gmail.com](mailto:miravaloff@gmail.com?subject=Paid%20e-commerce%20QA%20pilot) with a redacted description, authorized staging scope and desired deadline. Do not send private customer records or secrets in a public GitHub issue. For other technical work, see [Mira Val's paid pilot menu](../PAID_PILOTS.md) and [public service listings](../README.md).

The workflow is AI-assisted and human-reviewed. It does not imply years of prior employment, previous client contracts, or live payment-platform certification.
