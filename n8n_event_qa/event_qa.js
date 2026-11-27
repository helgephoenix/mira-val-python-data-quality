"use strict";

// Deterministic, in-memory QA fixture: not a production webhook service.
// All data is invented; state resets on every invocation.
function reconcile(events) {
  if (!Array.isArray(events)) throw new TypeError("events must be an array");
  const seen = new Set();
  const orders = new Map();
  const accepted = [];
  const duplicate = [];
  const rejected = [];
  const pendingRefunds = new Map();

  for (let index = 0; index < events.length; index++) {
    const e = events[index];
    const invalid = !e || typeof e !== "object" || Array.isArray(e) ||
      typeof e.event_id !== "string" || !/^[A-Za-z0-9_-]{1,60}$/.test(e.event_id) ||
      typeof e.order_id !== "string" || !/^[A-Za-z0-9_-]{1,60}$/.test(e.order_id) ||
      !["sale", "refund"].includes(e.type) ||
      !Number.isSafeInteger(e.amount_cents) || e.amount_cents <= 0 ||
      !Number.isFinite(Date.parse(e.occurred_at)) ||
      new Date(e.occurred_at).toISOString() !== e.occurred_at;
    if (invalid) {
      rejected.push({ index, reason: "INVALID_EVENT" });
      continue;
    }
    // Event IDs are idempotency keys only inside this single fixture run.
    if (seen.has(e.event_id)) {
      duplicate.push({ index, event_id: e.event_id });
      continue;
    }
    seen.add(e.event_id);
    if (e.type === "sale") {
      if (orders.has(e.order_id)) {
        rejected.push({ index, event_id: e.event_id, reason: "MULTIPLE_SALES_PER_ORDER" });
        continue;
      }
      const record = { order_id: e.order_id, sale_cents: e.amount_cents, refunded_cents: 0 };
      orders.set(e.order_id, record);
      accepted.push({ index, event_id: e.event_id, status: "SALE_RECORDED" });
      const pending = pendingRefunds.get(e.order_id) || [];
      for (const pendingEvent of pending) {
        if (record.refunded_cents + pendingEvent.amount_cents > record.sale_cents) {
          rejected.push({ index: pendingEvent.index, event_id: pendingEvent.event_id, reason: "REFUND_EXCEEDS_SALE" });
        } else {
          record.refunded_cents += pendingEvent.amount_cents;
          accepted.push({ index: pendingEvent.index, event_id: pendingEvent.event_id, status: "PENDING_REFUND_SETTLED" });
        }
      }
      pendingRefunds.delete(e.order_id);
    } else {
      const order = orders.get(e.order_id);
      if (!order) {
        const q = pendingRefunds.get(e.order_id) || [];
        q.push({ index, event_id: e.event_id, amount_cents: e.amount_cents });
        pendingRefunds.set(e.order_id, q);
        continue;
      }
      if (order.refunded_cents + e.amount_cents > order.sale_cents) {
        rejected.push({ index, event_id: e.event_id, reason: "REFUND_EXCEEDS_SALE" });
      } else {
        order.refunded_cents += e.amount_cents;
        accepted.push({ index, event_id: e.event_id, status: "REFUND_RECORDED" });
      }
    }
  }

  const pending = [...pendingRefunds.values()].flat().map(e => ({
    index: e.index, event_id: e.event_id, reason: "WAITING_FOR_SALE"
  }));
  const rows = [...orders.values()].sort((a, b) => a.order_id.localeCompare(b.order_id));
  const net_cents = rows.reduce((sum, r) => sum + r.sale_cents - r.refunded_cents, 0);
  return {
    summary: { input_events: events.length, accepted: accepted.length,
      duplicate: duplicate.length, rejected: rejected.length,
      pending: pending.length, orders: rows.length, net_cents },
    orders: rows, accepted, duplicate, rejected, pending
  };
}

// Permits standalone Node tests; n8n's exported Code node embeds this function
// without CommonJS and calls it with its own incoming fixture items.
if (typeof module !== "undefined" && module.exports) module.exports = { reconcile };
