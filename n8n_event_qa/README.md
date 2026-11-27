# Mira Val: Offline Event Idempotency QA — n8n Import Example

**Scope:** a deliberately small, importable 3-node workflow that runs only on a manual trigger, with invented sale/refund events. It showcases input validation, duplicate-event suppression, refund reconciliation, and an audit summary. It never contacts Gumroad, Airtable, an external API or a customer.

## Files

- `mira_event_qa_workflow.json`: n8n workflow (Manual Trigger -> synthetic data generator -> event validator). **Inactive on import**; no credentials.
- `event_qa.js`: deterministic, stand-alone JavaScript implementation of the code embedded in the workflow.
- `test_event_qa.cjs`: 22 Node.js tests including duplicate deliveries, malformed inputs, refund-before-sale, over-refunds and deterministic replay.
- `test_workflow.cjs`: 7 tests for export structure, connections and embedded Code-node evaluation with mocked `$input`.
- `build_workflow.py`: deterministic generator of the exported workflow from the unit-tested source.

## Reproduce without any services

```sh
python build_workflow.py
node --test test_event_qa.cjs test_workflow.cjs
```

Tests use Node.js built-ins only, with Python standard library only for JSON generation.

## n8n import and test (not yet completed)

In your own authorized n8n instance, import `mira_event_qa_workflow.json`, verify all three node parameters, click **Execute workflow** manually, and inspect the final `summary` and `orders`. The original 5-example fixture should produce 3 accepted events, one duplicate, one pending refund and 10,500 cents net. These outcomes were independently executed in Node's JavaScript engine using a mock `$input`. **No live n8n editor/runtime execution has been verified for this artifact**; import and node compatibility are subject to a real instance test.

## Limits

This is an **offline unit-level portfolio proof**, not a production integration, not a client deployment, and not a report of earned revenue. In-memory `seen` and `orders` reset on every execution: a real webhook requires a durable database with unique event-id constraints, signed webhook authenticity checks, transactional upserts, queue retries, secret handling and observability. Never activate this as a real receiver or send any personal/merchant data until scoped and explicitly approved. No automatic outbound messaging or external credentials.

Public pilot catalogue: https://helgephoenix.github.io/mira-val-python-data-quality/
