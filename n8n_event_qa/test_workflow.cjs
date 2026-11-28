"use strict";
const assert = require("node:assert/strict");
const { test } = require("node:test");
const fs = require("node:fs");
const { reconcile } = require("./event_qa");
const w = JSON.parse(fs.readFileSync(__dirname + "/mira_event_qa_workflow.json", "utf8"));
const fixture = w.nodes.find(n => n.name === "Generate Synthetic Events");
const validator = w.nodes.find(n => n.name === "Validate and Reconcile (In Memory)");
test("workflow is disabled and requires no credentials or HTTP nodes", () => {
  assert.equal(w.active, false);
  assert.equal(w.nodes.length, 3);
  assert.ok(w.nodes.every(n=>!n.credentials && !n.type.includes("httpRequest")));
});
test("all node references in connections exist", () => {
  const names = new Set(w.nodes.map(n=>n.name));
  for(const [from, spec] of Object.entries(w.connections)){
    assert.ok(names.has(from));
    for(const branches of spec.main)for(const edge of branches)assert.ok(names.has(edge.node));
  }
});
test("manual trigger then fixture then reconciler", () => {
  assert.equal(w.nodes[0].type, "n8n-nodes-base.manualTrigger");
  assert.equal(w.nodes[1].type, "n8n-nodes-base.code");
  assert.equal(w.nodes[2].type, "n8n-nodes-base.code");
});
test("fixture Code node executes and returns five synthetic events", () => {
  const output = new Function(fixture.parameters.jsCode)();
  assert.equal(output.length,1);assert.equal(output[0].json.events.length,5);
  assert.ok(output[0].json.events.every(e=>e.order_id.startsWith("order_")));
});
test("reconcile Code node evaluates with mocked n8n input", () => {
  const generated = new Function(fixture.parameters.jsCode)();
  const result = new Function("$input", validator.parameters.jsCode)({first:()=>generated[0]});
  assert.deepEqual(result,[{json:reconcile(generated[0].json.events)}]);
});
test("expected demo totals are stable", () => {
  const input = new Function(fixture.parameters.jsCode)()[0].json;
  const result = new Function("$input",validator.parameters.jsCode)({first:()=>({json:input})})[0].json;
  assert.equal(result.summary.input_events, 5);
  assert.equal(result.summary.accepted, 3);
  assert.equal(result.summary.duplicate, 1);
  assert.equal(result.summary.pending, 1);
  assert.equal(result.summary.net_cents, 10500);
});
test("embedded Code source includes same core logic as unit-tested file", () => {
  const core = fs.readFileSync(__dirname + "/event_qa.js", "utf8").split("// Permits standalone Node tests;")[0].trimEnd();
  // Windows Git checkout can use CRLF while JSON generation normalizes to LF.
  const normalizeEol = s => s.replace(/\r\n/g, "\n");
  assert.ok(normalizeEol(validator.parameters.jsCode).startsWith(normalizeEol(core)));
});
