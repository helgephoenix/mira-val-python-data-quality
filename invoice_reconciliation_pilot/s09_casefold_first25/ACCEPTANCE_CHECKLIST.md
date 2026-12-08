# S09 one acceptance checklist — synthetic 25-row invoice ID casefold guard

- [x] The published owned invoice validator and original source SHA256/Git blob were read and pinned before implementation.
- [x] A reproducible original validator gap was shown: two case-variant fictional IDs produce zero issues before the fix.
- [x] The narrow fix emits review-only potential casefold collisions without changing IDs or existing exact duplicate logic.
- [x] Twenty-five synthetic records used; original bytes remain identical to the separate original copy.
- [x] All 25 rows have a deterministic SHA256-per-row decision log with no private source values.
- [x] Exactly 6 uniquely safe fictional outer-whitespace trims, 8 collision-group HOLDs and 11 unchanged.
- [x] Baseline issue count 1; improved count 4 (3 new reviews), no original issue removed.
- [x] All field changes are limited to an explicitly documented synthetic-only invoice ID ASCII trim rule; money/date/currency unchanged.
- [x] Python 3.12 native Windows regression tests include positive and negative cases; actual stdout/receipt hashes saved by Surface.
- [x] The delivery manifest stores SHA256 and sizes for every generated file; rerun uses verify-only.
- [ ] An actual buyer approves case-sensitivity semantics, permission to handle real data, price, deadline and secure payment.
- [ ] A real pilot and payment exist. **Not claimed.**

S09 technical preview passes; no buyer contact, order, paid API, new tabs or old UNKNOWN replay.
