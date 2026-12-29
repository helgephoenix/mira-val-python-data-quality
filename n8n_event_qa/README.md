# Mira Val: Offline Event Idempotency QA — n8n Import Example

**Scope:** a deliberately small, importable 3-node workflow that runs only on a manual trigger, with invented sale/refund events. It showcases input validation, duplicate-event suppression, refund reconciliation, and an audit summary. It never contacts Gumroad, Airtable, an external API or a customer.

## Files

- `mira_event_qa_workflow.json`: n8n workflow (Manual Trigger -> synthetic data generator -> event validator). **Inactive on import**; no credentials.
- `event_qa.js`: deterministic, stand-alone JavaScript implementation of the code embedded in the workflow.
- `test_event_qa.cjs`: 22 Node.js tests including duplicate deliveries, malformed inputs, refund-before-sale, over-refunds and deterministic replay.
- `test_workflow.cjs`: 7 tests for export structure, connections and embedded Code-node evaluation with mocked `$input`.
- `test_event_id_conflict.cjs`: 6 tests for repeated IDs and canonical-field conflicts.
- `test_numeric_guard.cjs`: 7 tests for canonical timestamp types, exact safe-integer limits, overflow HOLD and mocked workflow output.
- `test_overflow_uncommitted.cjs`: 1 illustrative test of uncommitted overflow-HOLD retry policy.
- `build_workflow.py`: deterministic generator of the exported workflow from the unit-tested source.

## Reproduce without any services

```sh
python build_workflow.py
node --test test_event_qa.cjs test_workflow.cjs test_event_id_conflict.cjs test_numeric_guard.cjs test_overflow_uncommitted.cjs
```

Tests use Node.js built-ins only, with Python standard library only for JSON generation. The combined suite contains 43 offline test cases (22 + 7 + 6 + 7 + 1). The isolated candidate passed all 43 on Node.js v24.24.0 on Linux; this result is not a live n8n run or a client deployment.

## n8n import and test (not yet completed)

In your own authorized n8n instance, import `mira_event_qa_workflow.json`, verify all three node parameters, click **Execute workflow** manually, and inspect the final `summary` and `orders`. The original 5-example fixture should produce 3 accepted events, one duplicate, one pending refund and 10,500 cents net. These outcomes were independently executed in Node's JavaScript engine using a mock `$input`. **No live n8n editor/runtime execution has been verified for this artifact**; import and node compatibility are subject to a real instance test.

## Limits

This is an **offline unit-level portfolio proof**, not a production integration, not a client deployment, and not a report of earned revenue. In-memory `seen` and `orders` reset on every execution: a real webhook requires a durable database with unique event-id constraints, signed webhook authenticity checks, transactional upserts, queue retries, secret handling and observability. Never activate this as a real receiver or send any personal/merchant data until scoped and explicitly approved. No automatic outbound messaging or external credentials.

Public pilot catalogue: https://helgephoenix.github.io/mira-val-python-data-quality/

## Isolated candidate: event-ID content conflict
For this candidate, canonical equality means equality of the five validated schema fields, independent of property order and extra unknown fields. Exact repeats remain duplicates; changed valid content for an already seen ID is rejected with EVENT_ID_CONTENT_CONFLICT_HOLD and must be reviewed. The first validated observation committed to `seen` pins its ID for the run, including pending and business-rejected events. An overflow-HOLD sale is uncommitted and does not pin the ID (see v2 below); malformed inputs are rejected before identity comparison. This does not roll back previously accepted rows, declare the whole result safe, or guarantee persistent idempotency across runs. Consumers must treat the conflict reason as HOLD for review. No live n8n execution is claimed.
Run additional offline regressions: `node --test test_event_id_conflict.cjs`.

## Candidate v2: timestamp and exact integer guard
Accept only string timestamps matching the existing canonical ISO rendering; non-string JSON values are invalid. Arithmetic is exact internally; output amounts remain safe JSON numbers. A sale and its pending refunds are staged as one transaction, allowing exact net at MAX_SAFE_INTEGER even if an intermediate sum would overflow. If the resulting aggregate exceeds MAX_SAFE_INTEGER, report NET_CENTS_OVERFLOW_HOLD without changing orders, pending refunds, or seen IDs. An overflow-HOLD sale has no accepted effect and does not pin its ID. After a valid compensating refund frees capacity, a later retry with the same or changed valid payload may be accepted; the first observation committed to `seen` then pins the ID. This is not a second accepted effect: the earlier HOLD remains in the audit, and later changed content after commitment is a conflict. No global rollback, monetary/legal guarantees, persistence, real runtime, or live integration are claimed. This conservative per-transaction aggregate bound is an explicit candidate policy, not a production requirement. Run `node --test test_numeric_guard.cjs` for the extra regressions.

Illustrative policy regression: `node --test test_overflow_uncommitted.cjs`.
