"use strict";
const assert = require("node:assert/strict");
const { test } = require("node:test");
const { reconcile } = require("./event_qa");
const stamp = "2026-11-28T00:00:00.000Z";
const sale = (id, order, cents=500) => ({event_id:id,order_id:order,type:"sale",amount_cents:cents,occurred_at:stamp});
const refund = (id, order, cents=500) => ({event_id:id,order_id:order,type:"refund",amount_cents:cents,occurred_at:stamp});

test("empty fixture is neutral", () => {
  assert.deepEqual(reconcile([]).summary,{input_events:0,accepted:0,duplicate:0,rejected:0,pending:0,orders:0,net_cents:0});
});
test("record one sale", () => {
  const r=reconcile([sale("s1","o1")]); assert.equal(r.summary.net_cents,500);assert.equal(r.summary.accepted,1);
});
test("duplicate event id skipped", () => {
  const r=reconcile([sale("s1","o1"),sale("s1","o1")]); assert.equal(r.summary.duplicate,1);assert.equal(r.summary.net_cents,500);
});
test("independent sales accumulate", () => {
  const r=reconcile([sale("s1","o1"),sale("s2","o2",200)]); assert.equal(r.summary.net_cents,700);assert.equal(r.summary.orders,2);
});
test("sale then full refund", () => {
  const r=reconcile([sale("s1","o1"),refund("r1","o1")]); assert.equal(r.summary.net_cents,0);assert.equal(r.summary.accepted,2);
});
test("refund before sale settles correctly", () => {
  const r=reconcile([refund("r1","o1"),sale("s1","o1")]); assert.equal(r.summary.net_cents,0);assert.equal(r.summary.pending,0);assert.equal(r.summary.accepted,2);
});
test("unpaired refund stays pending and is not booked", () => {
  const r=reconcile([refund("r1","o1")]); assert.equal(r.summary.net_cents,0);assert.equal(r.summary.pending,1);
});
test("over-refund is rejected", () => {
  const r=reconcile([sale("s1","o1"),refund("r1","o1",600)]); assert.equal(r.summary.rejected,1);assert.equal(r.summary.net_cents,500);
});
test("over-refund before sale is rejected", () => {
  const r=reconcile([refund("r1","o1",600),sale("s1","o1")]); assert.equal(r.summary.rejected,1);assert.equal(r.summary.net_cents,500);
});
test("partials cannot over-refund cumulative sale", () => {
  const r=reconcile([sale("s1","o1"),refund("r1","o1",250),refund("r2","o1",300)]);
  assert.equal(r.summary.net_cents,250);assert.equal(r.summary.rejected,1);
});
test("exact cumulative full refund permitted", () => {
  const r=reconcile([sale("s1","o1"),refund("r1","o1",200),refund("r2","o1",300)]);
  assert.equal(r.summary.net_cents,0);assert.equal(r.summary.rejected,0);
});
test("multiple sale IDs for same order not double counted", () => {
  const r=reconcile([sale("s1","o1"),sale("s2","o1")]);assert.equal(r.summary.rejected,1);assert.equal(r.summary.net_cents,500);
});
test("non-array input fails closed", () => assert.throws(()=>reconcile({}),TypeError));
test("malformed data quarantined without leaking fields", () => {
  const r=reconcile([{event_id:"invalid",order_id:"o1",type:"sale",amount_cents:"500",occurred_at:stamp}]);
  assert.equal(r.summary.rejected,1); assert.equal(JSON.stringify(r).includes("invalid"),false);
});
test("empty identifiers rejected", () => assert.equal(reconcile([sale("","o1")]).summary.rejected,1));
test("negative amount rejected", () => assert.equal(reconcile([sale("s1","o1",-500)]).summary.rejected,1));
test("fractional cents rejected", () => assert.equal(reconcile([sale("s1","o1",1.1)]).summary.rejected,1));
test("impossible timestamp rejected", () => assert.equal(reconcile([{...sale("s1","o1"),occurred_at:"not a date"}]).summary.rejected,1));
test("unsafe integer rejected", () => assert.equal(reconcile([sale("s1","o1",Number.MAX_SAFE_INTEGER+1)]).summary.rejected,1));
test("reject unsupported type", () => assert.equal(reconcile([{...sale("s1","o1"),type:"chargeback"}]).summary.rejected,1));
test("refunds cannot mint revenue", () => {
  const r=reconcile([refund("r1","o1"),refund("r2","o2")]);assert.equal(r.summary.net_cents,0);assert.equal(r.summary.pending,2);
});
test("mixed event replay retains deterministic output", () => {
  const events=[refund("r1","o2",200),sale("s1","o1",300),sale("s2","o2",300),sale("s1","o1",300)];
  assert.deepEqual(reconcile(events),reconcile(events));assert.equal(reconcile(events).summary.net_cents,400);
});
