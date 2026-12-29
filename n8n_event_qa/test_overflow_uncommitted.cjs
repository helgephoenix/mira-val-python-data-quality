"use strict";
const assert = require("node:assert/strict");
const { test } = require("node:test");
const { reconcile } = require("./event_qa");
test("uncommitted overflow-HOLD leaves ID unpinned; changed retry may commit once",()=>{
  const stamp="2026-11-28T00:00:00.000Z";
  const max=Number.MAX_SAFE_INTEGER;
  const sale=(event_id,order_id,amount_cents)=>({event_id,order_id,type:"sale",amount_cents,occurred_at:stamp});
  const first=sale("a","a",max);
  const held=sale("b","b",3);
  const compensation={...sale("refund-a","a",2),type:"refund"};
  const changed={...held,amount_cents:2};
  const r=reconcile([first,held,compensation,changed,changed,held]);
  assert.equal(r.summary.net_cents,max);
  assert.deepEqual(r.rejected,[{index:1,event_id:"b",reason:"NET_CENTS_OVERFLOW_HOLD"},{index:5,event_id:"b",reason:"EVENT_ID_CONTENT_CONFLICT_HOLD"}]);
  assert.deepEqual(r.accepted.filter(x=>x.event_id==="b"),[{index:3,event_id:"b",status:"SALE_RECORDED"}]);
  assert.deepEqual(r.duplicate,[{index:4,event_id:"b"}]);
  assert.deepEqual(r.orders.find(x=>x.order_id==="b"),{order_id:"b",sale_cents:2,refunded_cents:0});
});
