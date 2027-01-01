"use strict";

// Deterministic, in-memory QA fixture: not a production webhook service.
// All data is invented; state resets on every invocation.
function reconcile(events) {
  if (!Array.isArray(events)) throw new TypeError("events must be an array");
  const seen = new Map();
  const orders = new Map();
  const accepted = [];
  const duplicate = [];
  const rejected = [];
  const pendingRefunds = new Map();
  const maxSafe = BigInt(Number.MAX_SAFE_INTEGER);
  let net = 0n;

  for (let index = 0; index < events.length; index++) {
    const e = events[index];
    const invalid = !e || typeof e !== "object" || Array.isArray(e) ||
      typeof e.event_id !== "string" || !/^[A-Za-z0-9_-]{1,60}$/.test(e.event_id) ||
      typeof e.order_id !== "string" || !/^[A-Za-z0-9_-]{1,60}$/.test(e.order_id) ||
      !["sale", "refund"].includes(e.type) ||
      !Number.isSafeInteger(e.amount_cents) || e.amount_cents <= 0 ||
      typeof e.occurred_at !== "string" ||
      !Number.isFinite(Date.parse(e.occurred_at)) ||
      new Date(e.occurred_at).toISOString() !== e.occurred_at;
    if (invalid) {
      rejected.push({ index, reason: "INVALID_EVENT" });
      continue;
    }
    // Within this fixture, equality is defined by the five validated fields.
    // Unknown fields do not affect reconciliation; they remain outside this contract.
    const canonical = JSON.stringify([e.event_id, e.order_id, e.type, e.amount_cents, e.occurred_at]);
    if (seen.has(e.event_id)) {
      if (seen.get(e.event_id) === canonical) {
        duplicate.push({ index, event_id: e.event_id });
      } else {
        rejected.push({ index, event_id: e.event_id, reason: "EVENT_ID_CONTENT_CONFLICT_HOLD" });
      }
      continue;
    }
    if (e.type === "sale") {
      if (orders.has(e.order_id)) {
        seen.set(e.event_id, canonical);
        rejected.push({ index, event_id: e.event_id, reason: "MULTIPLE_SALES_PER_ORDER" });
        continue;
      }
      // Stage the sale and its pending refunds before committing any state.
      const sale = BigInt(e.amount_cents);
      let refunded = 0n;
      const settled = [];
      const excess = [];
      const pending = pendingRefunds.get(e.order_id) || [];
      for (const pendingEvent of pending) {
        const amount = BigInt(pendingEvent.amount_cents);
        if (refunded + amount > sale) {
          excess.push(pendingEvent);
        } else {
          refunded += amount;
          settled.push(pendingEvent);
        }
      }
      const next = net + sale - refunded;
      if (next > maxSafe) {
        rejected.push({ index, event_id: e.event_id, reason: "NET_CENTS_OVERFLOW_HOLD" });
        continue;
      }
      seen.set(e.event_id, canonical);
      orders.set(e.order_id, { order_id: e.order_id, sale_cents: e.amount_cents,
        refunded_cents: Number(refunded) });
      net = next;
      accepted.push({ index, event_id: e.event_id, status: "SALE_RECORDED" });
      for (const p of settled) {
        accepted.push({ index: p.index, event_id: p.event_id, status: "PENDING_REFUND_SETTLED" });
      }
      for (const p of excess) {
        rejected.push({ index: p.index, event_id: p.event_id, reason: "REFUND_EXCEEDS_SALE" });
      }
      pendingRefunds.delete(e.order_id);
    } else {
      seen.set(e.event_id, canonical);
      const order = orders.get(e.order_id);
      if (!order) {
        const q = pendingRefunds.get(e.order_id) || [];
        q.push({ index, event_id: e.event_id, amount_cents: e.amount_cents });
        pendingRefunds.set(e.order_id, q);
        continue;
      }
      const amount = BigInt(e.amount_cents);
      const refunded = BigInt(order.refunded_cents) + amount;
      if (refunded > BigInt(order.sale_cents)) {
        rejected.push({ index, event_id: e.event_id, reason: "REFUND_EXCEEDS_SALE" });
      } else {
        order.refunded_cents = Number(refunded);
        net -= amount;
        accepted.push({ index, event_id: e.event_id, status: "REFUND_RECORDED" });
      }
    }
  }

  const pending = [...pendingRefunds.values()].flat().map(e => ({
    index: e.index, event_id: e.event_id, reason: "WAITING_FOR_SALE"
  }));
  const rows = [...orders.values()].sort((a, b) => a.order_id.localeCompare(b.order_id));
  const net_cents = Number(net);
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
