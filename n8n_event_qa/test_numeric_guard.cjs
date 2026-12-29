"use strict";
const assert = require("node:assert/strict");
const { test } = require("node:test");
const { reconcile } = require("./event_qa");
const fs = require("node:fs");
const MAX=Number.MAX_SAFE_INTEGER;
const stamp="2026-11-28T00:00:00.000Z";
const sale=(id,order,amount)=>({event_id:id,order_id:order,type:"sale",amount_cents:amount,occurred_at:stamp});
const refund=(id,order,amount)=>({...sale(id,order,amount),type:"refund"});
const hold="NET_CENTS_OVERFLOW_HOLD";
test("non-string JSON timestamps are invalid without throwing",()=>{
  const vals=[{toString:null},["2026-11-28T00:00:00.000Z"],null,123];
  const r=reconcile(vals.map((occurred_at,i)=>({...sale(String(i),"o",1),occurred_at})));
  assert.equal(r.summary.rejected,4);
  assert.ok(r.rejected.every(x=>x.reason==="INVALID_EVENT"));
});
test("safe maximum survives unsafe intermediate when pending refund settles",()=>{
  const r=reconcile([sale("a","a",MAX),refund("p","b",2),sale("b","b",2)]);
  assert.equal(r.summary.net_cents,MAX);
  assert.equal(r.summary.accepted,3);
  assert.equal(r.summary.rejected,0);
  assert.equal(r.summary.pending,0);
});
test("aggregate overflow is HOLD with no order or second effect",()=>{
  const r=reconcile([sale("a","a",MAX),sale("b","b",1)]);
  assert.deepEqual(r.rejected,[{index:1,event_id:"b",reason:hold}]);
  assert.equal(r.summary.accepted,1);
  assert.equal(r.summary.net_cents,MAX);
  assert.deepEqual(r.orders.map(x=>x.order_id),["a"]);
});
test("overflow does not consume ID or pending refund; exact retry may settle",()=>{
  const r=reconcile([sale("a","a",MAX),refund("p","b",2),sale("b","b",3),
    refund("r","a",1),sale("b","b",3)]);
  assert.deepEqual(r.rejected,[{index:2,event_id:"b",reason:hold}]);
  assert.equal(r.summary.accepted,4);
  assert.equal(r.summary.duplicate,0);
  assert.equal(r.summary.pending,0);
  assert.equal(r.summary.net_cents,MAX);
});
test("overflow preserves pending refunds without replay",()=>{
  const r=reconcile([sale("a","a",MAX),refund("p","b",2),sale("b","b",3)]);
  assert.equal(r.summary.net_cents,MAX);
  assert.equal(r.summary.pending,1);
  assert.deepEqual(r.pending,[{index:1,event_id:"p",reason:"WAITING_FOR_SALE"}]);
  assert.equal(r.rejected[0].reason,hold);
});
test("maximum refund arithmetic never rounds or leaks BigInt into JSON",()=>{
  const r=reconcile([sale("a","a",MAX),refund("r1","a",MAX-1),refund("r2","a",2),refund("r3","a",1)]);
  assert.equal(r.summary.net_cents,0);
  assert.equal(r.orders[0].refunded_cents,MAX);
  assert.deepEqual(r.rejected,[{index:2,event_id:"r2",reason:"REFUND_EXCEEDS_SALE"}]);
  assert.deepEqual(JSON.parse(JSON.stringify(r)),r);
});
test("exported workflow mocked Code node applies both guards and yields JSON",()=>{
  const w=JSON.parse(fs.readFileSync(__dirname+"/mira_event_qa_workflow.json","utf8"));
  const n=w.nodes.find(x=>x.name==="Validate and Reconcile (In Memory)");
  const events=[{...sale("bad","bad",1),occurred_at:{toString:null}},sale("a","a",MAX),sale("b","b",1)];
  const r=new Function("$input",n.parameters.jsCode)({first:()=>({json:{events}})})[0].json;
  assert.deepEqual(r,reconcile(events));
  assert.deepEqual(r.rejected.map(x=>x.reason),["INVALID_EVENT",hold]);
  assert.deepEqual(JSON.parse(JSON.stringify(r)),r);
});
