# C07 — offline deterministic HTTP API failure/recovery rehearsal

**Original synthetic portfolio work. No buyer API has been contacted, no customer-owned fixture has been supplied, and no real service recovery, bid, contract or payment is claimed.** All HTTP activity in this package is a Python in-memory stub. It does not import network clients or make DNS/socket requests.

## Source and buyer context

Verified against six SHA-256-pinned **Surface B A17** read-only local artifacts (including A17 public evidence, 34-test diagnostic source, input contract, synthetic triage and HOLD handoff). A17's original model classifies five fictional Windows service/process/port/import/health observations. **C07 is different:** it executes strict scripted request/response stubs and classifies HTTP-level retry, recovery, timeout and authorization outcomes with a two-attempt upper bound.

The A17 official public listing is [Freelancer #40852408 — Suporte / Troubleshooting / Reativar APIs Python](https://www.freelancer.com/projects/api-developmet/Suporte-Troubleshooting-Reativar-APIs.html), advertised at **€8–30** when A17 verified HTTP 200 on **7 December 2026 at 21:12 UTC**. It requests support for *existing* Python APIs hosted on a local Windows server, **not new API development**. This C07 project does not independently establish current listing availability, bidding eligibility, customer authorization or acceptance. A17's bid gate is HOLD; only **Acer RIGHT** may separately verify and manage any future outreach.

## Included files

- [Executable standalone Python 3.12 stdlib CLI](offline_http_triage.py).
- [Exactly two original fictional HTTP response sequences](synthetic_two_failures.jsonl), representing future buyer-owned *test-only* scenarios **by analogy**, not samples from that buyer.
- [48 actual Windows regression tests](test_offline_http_triage.py): bounded fixtures, retry correctness, 401/403/429 fail-closed, timeout simulation, non-leakage of headers, deterministic reports and offline-only execution.
- [One-page Portuguese–English €25 milestone and acceptance](C07_PT_EN_EUR25_MILESTONE.md), marked UNSENT and not a service restoration warranty.

## Run locally

```powershell
cd api_http_stub_c07
python -B -m unittest -v test_offline_http_triage.py
python -B offline_http_triage.py synthetic_two_failures.jsonl --out offline_demo_reports
```

**Expected CLI exit code: 0** (both fictional scenarios *classified*, **not** necessarily fixed). `HOLD` / exit code 2 means invalid input. Two immutable-in-meaning output files are produced (they can be replaced only in a user-selected output directory): `attempts.jsonl`, an attempt-by-attempt redacted audit trail, and `summary.json`, with SHA-256 of input and attempt trace. No raw request/response body, credential, header value or real URL is recorded. Re-running on identical fictional inputs produces byte-for-byte identical reports, with no timestamps, randomness, network dependencies or side effects.

## Two controlled synthetic failures

| Fictional case | Scripted response | Harness behavior | Classification |
|---|---|---|---|
| `demo-orders` | HTTP 503 then HTTP 200 | One bounded simulated retry | `SIMULATED_RECOVERY_AFTER_RETRY`; real uptime not confirmed |
| `demo-inventory` | HTTP 401 | **Stop immediately**, no retry | `AUTH_HOLD_NO_RETRY`; inspect approved authorization scope offline |

Both are **GET** requests to static dummy paths `/demo/orders/health` and `/demo/inventory/health`, not hostnames. Request header values are strictly whitelisted fictional markers, and all are masked as `[REDACTED]` in trace output; response headers are similarly redacted. Simulated timeout budget is between **100 and 750 milliseconds**, with **at most two calls per case** to the in-memory stub. **No actual timeout waits occur**. Unknown methods/paths, non-fictional headers/tokens, unsupported statuses, duplicate JSON keys, excessive records/steps, missing cases, real hostnames and unapproved data fail closed. This is a fixed synthetic test contract, not a general-purpose private-data scanner or a service-probing tool.

## Buyer acceptance and exclusions

See [PT/EN one-page €25 no-guarantees proposal](C07_PT_EN_EUR25_MILESTONE.md) for a bounded hypothetical read-only diagnostic of **up to two buyer-owned existing Windows Python APIs** (maximum 90 minutes) after written ownership, scope, safe access and secure platform payment terms are agreed. The presently executable C07 harness is only an offline reproducibility demo; buyer-owned API checks would require **separate express authorization and tools**. In the proposed diagnostic milestone, acceptance is a concise findings table, classified hypothesis/unknown and safe next steps; **not production restoration**.

**Never run against a real buyer API without consent.** This package cannot prove a buyer's root cause, availability, reliability, framework, endpoint behavior or payment entitlement. No services are started/stopped, no remote server touched, no credentials copied, no paid API, no new browser tab, no buyer outreach, no UNKNOWN send replay.
