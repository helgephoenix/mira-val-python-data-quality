# Offline Gumroad sale/refund -> Airtable upsert simulator

**Independent synthetic demonstration — not a commissioned client deliverable.**

Run with Python 3.12+, standard library only:

- python -m unittest -v test_gumroad_offline
- python gumroad_offline.py

The 15 synthetic tests cover duplicate delivery, failure/retry, out-of-order sale/refund records, and an Airtable-style upsert payload keyed on SaleKey. No real HTTP requests, purchases, refunds, private records, API tokens or external payments occur.

**Not production-ready.** A real deployment needs Gumroad merchant API event validation/authentication, scoped credentials, client-approved Airtable schema, rate-limit and retry/backoff policies, monitoring and concurrency controls. A successful external write followed by a crash before local acknowledgement can cause a repeated request. The stable SaleKey mitigates duplicate records, but does NOT provide a general exactly-once guarantee.

The implementation uses synthetic fixture fields mirroring common Gumroad sale/refund events; actual production resource payloads must be verified and adapted with the client.
