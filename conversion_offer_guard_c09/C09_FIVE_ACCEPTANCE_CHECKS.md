# C09 — Five buyer-facing acceptance checks / quote-link QA

**UNSENT — entirely synthetic portfolio proof, not a buyer contract or delivered customer service.**

This package tests the public wording for two small potential pilots without sending a message, reading an invoice, processing customer data or checking a payment. **Indicative prices:** CSV import rescue **from USD 29** and invoice CSV validation **from USD 49**. Quotes are not guaranteed and may change after a buyer approves an exact written scope.

| Gate | Exact objective acceptance rule | Evidence |
|---|---|---|
| 1 — Price | CSV card says `from $29`; invoice card says `from $49`; corresponding README explains each indicative rate | 2 static checks |
| 2 — Bounded scope | Each offer explicitly limits inputs to **500 rows / 20 columns**, invoice to **1 MB**, and CSV rescue to one import error or two agreed rules | 2 static checks |
| 3 — Verifiable proof | Each relevant service card links directly to the **public source and synthetic tests** for the same offer | 2 static checks and live GET evidence kept locally on Surface A |
| 4 — Contact request | Exactly one service email CTA goes to the public Mira Val contact address with the matching **USD 29** or **USD 49** price and service in its subject | 2 static checks; **deliverability and buyer identity not tested** |
| 5 — Safe enquiry and authorization | GitHub contact sign-in disclosure, public-issue privacy warning, no customer data before agreement and funding-before-work warning remain; no unauthorized scheme links | 2 static checks |

**Delivered evidence:** deterministic `acceptance_matrix.csv` (ten gates), `summary.json` with SHA-256 of HTML/READMEs/contract and matrix, a runnable Python 3.12 stdlib CLI and independently repeatable regression tests. The **120-word [UNSENT draft](C09_UNSENT_QUOTE_120_WORDS.txt)** covers the two alternative small milestones and explicit non-guarantees. A failed gate returns `HOLD` and is a required correction, **not an authorization to contact someone**.

**Payment and acceptance:** Any real pilot begins only after the actual requester, source/data permissions, written input/output scope, schedule, review steps and a **funded milestone or mutually agreed protected arrangement** are independently confirmed. Delivery of reproducible findings is the proposed acceptance, **not** a guarantee of imports working, accounting correctness, perfect quality, conversion, replies or earnings.

**Excluded:** browser clicking, email delivery or sending, customer orders, deposits, client datasets, real invoices, paid APIs, unverified Freelancer bids, automated outreach, contract signatures and revisions outside agreed scope. The present output is a **static local copy**; current live HTTP status and links were checked separately and captured on Surface A, not by this CLI.

**Acer RIGHT route:** `HOLD_NO_TARGET_AUTHORITY_OR_EXCLUSIVITY` until a first-party buyer-initiated request or a legal permitted platform application is verified; independently verify exact target-specific entitlement, deduplication including old UNKNOWN, permissions and funded/approved scope. Acer RIGHT only may evaluate **one** uniquely authorized outbound afterwards. Surface A sends nothing.
