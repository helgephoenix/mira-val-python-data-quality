"use strict";
const assert = require("node:assert/strict");
const { test } = require("node:test");
const fs = require("node:fs");
const { reconcile } = require("./event_qa");
const original = {event_id:"s1",order_id:"o1",type:"sale",amount_cents:500,occurred_at:"2026-11-28T00:00:00.000Z"};
const conflict = "EVENT_ID_CONTENT_CONFLICT_HOLD";
test("validated-field equality ignores object key order and non-schema fields", () => {
  const reordered = {extra:"ignored",occurred_at:original.occurred_at,amount_cents:500,type:"sale",order_id:"o1",event_id:"s1"};
  const r = reconcile([original,reordered]);
  assert.equal(r.summary.duplicate,1);
  assert.equal(r.summary.rejected,0);
  assert.equal(r.summary.net_cents,500);
});
test("same ID changed amount is HOLD, no second effect, original seen state retained", () => {
  const r = reconcile([original,{...original,amount_cents:700},original]);
  assert.deepEqual(r.rejected,[{index:1,event_id:"s1",reason:conflict}]);
  assert.equal(r.summary.accepted,1);
  assert.equal(r.summary.duplicate,1);
  assert.equal(r.summary.net_cents,500);
});
test("same ID changed order, type or timestamp is HOLD", () => {
  for (const change of [{order_id:"o2"},{type:"refund"},{occurred_at:"2026-11-28T00:00:01.000Z"}]) {
    const r = reconcile([original,{...original,...change}]);
    assert.deepEqual(r.rejected,[{index:1,event_id:"s1",reason:conflict}]);
    assert.equal(r.summary.net_cents,500);
    assert.equal(r.summary.orders,1);
    assert.equal(r.summary.duplicate,0);
  }
});
test("valid but business-rejected first ID is pinned, cannot replay altered content", () => {
  const tooMuch = {...original,event_id:"r1",type:"refund",amount_cents:600};
  const r = reconcile([original,tooMuch,{...tooMuch,amount_cents:200}]);
  assert.deepEqual(r.rejected.map(x=>x.reason),["REFUND_EXCEEDS_SALE",conflict]);
  assert.equal(r.summary.net_cents,500);
});
test("malformed repeated ID is still invalid and does not replace valid canonical state", () => {
  const r = reconcile([original,{...original,amount_cents:"500"},original]);
  assert.deepEqual(r.rejected,[{index:1,reason:"INVALID_EVENT"}]);
  assert.equal(r.summary.duplicate,1);
  assert.equal(r.summary.net_cents,500);
});
test("embedded workflow mock has same HOLD classification", () => {
  const w = JSON.parse(fs.readFileSync(__dirname + "/mira_event_qa_workflow.json","utf8"));
  const n = w.nodes.find(x=>x.name==="Validate and Reconcile (In Memory)");
  const events=[original,{...original,amount_cents:700}];
  const r=new Function("$input",n.parameters.jsCode)({first:()=>({json:{events}})})[0].json;
  assert.deepEqual(r,reconcile(events));
  assert.equal(r.rejected[0].reason,conflict);
});
