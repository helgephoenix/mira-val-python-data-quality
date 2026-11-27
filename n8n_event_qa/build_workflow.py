"""Build an importable, inactive n8n workflow; no live webhook or credentials."""
import json
from pathlib import Path

base = Path(__file__).parent
logic = (base / "event_qa.js").read_text(encoding="utf-8")
# CommonJS export is unused in the n8n Code node.
logic = logic.split("// Permits standalone Node tests;")[0].rstrip()
fixture = [
    {"event_id": "sale_01", "order_id": "order_01", "type": "sale", "amount_cents": 7500, "occurred_at": "2026-11-28T00:00:00.000Z"},
    {"event_id": "refund_02", "order_id": "order_02", "type": "refund", "amount_cents": 2000, "occurred_at": "2026-11-28T00:01:00.000Z"},
    {"event_id": "sale_02", "order_id": "order_02", "type": "sale", "amount_cents": 5000, "occurred_at": "2026-11-28T00:02:00.000Z"},
    {"event_id": "sale_01", "order_id": "order_01", "type": "sale", "amount_cents": 7500, "occurred_at": "2026-11-28T00:00:00.000Z"},
    {"event_id": "refund_03", "order_id": "order_03", "type": "refund", "amount_cents": 1500, "occurred_at": "2026-11-28T00:04:00.000Z"}
]
fixture_js = "return [{json:{events:" + json.dumps(fixture, ensure_ascii=True, separators=(",", ":")) + "}}];"
validation_js = logic + "\nconst incoming = $input.first().json.events;\nreturn [{json:reconcile(incoming)}];\n"
workflow = {
  "name": "Mira Val | Offline Event Idempotency QA (Synthetic)",
  "nodes": [
    {"parameters": {}, "id": "mira-manual-trigger", "name": "Manual Trigger", "type": "n8n-nodes-base.manualTrigger", "typeVersion": 1, "position": [200, 320]},
    {"parameters": {"mode": "runOnceForAllItems", "jsCode": fixture_js}, "id": "mira-fixture", "name": "Generate Synthetic Events", "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [450, 320]},
    {"parameters": {"mode": "runOnceForAllItems", "jsCode": validation_js}, "id": "mira-validator", "name": "Validate and Reconcile (In Memory)", "type": "n8n-nodes-base.code", "typeVersion": 2, "position": [700, 320]}
  ],
  "connections": {
    "Manual Trigger": {"main": [[{"node": "Generate Synthetic Events", "type": "main", "index": 0}]]},
    "Generate Synthetic Events": {"main": [[{"node": "Validate and Reconcile (In Memory)", "type": "main", "index": 0}]]}
  },
  "active": False,
  "settings": {"executionOrder": "v1"},
  "tags": [],
  "pinData": {}
}
(base / "mira_event_qa_workflow.json").write_text(json.dumps(workflow, indent=2, ensure_ascii=False)+"\n", encoding="utf-8")
print("GENERATED",len(workflow["nodes"]),"nodes; fixture",len(fixture),"events; inactive",not workflow["active"])
