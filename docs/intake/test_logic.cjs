"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const {makePlan, SERVICES, EMAIL} = require("./logic.js");

const standard = (patch = {}) => ({
  task_type: "csv_audit", approximate_records: 250,
  data_is_synthetic: true, raw_personal_data: false, contains_credentials: false,
  acceptance_criteria_defined: true, ...patch
});

test("ready only as human-reviewed, unsigned enquiry", () => {
  const p = makePlan(standard());
  assert.equal(p.status, "ready");
  assert.equal(p.humanApprovalRequired, true);
  assert.ok(p.draftUrl.startsWith("mailto:" + EMAIL + "?"));
  assert.ok(p.draftUrl.includes("subject=") && p.draftUrl.includes("body="));
  assert.ok(decodeURIComponent(p.draftUrl).includes("No raw customer records"));
});

test("all three service prices are non-binding ranges", () => {
  for (const [task, item] of Object.entries(SERVICES)) {
    const p = makePlan(standard({task_type: task}));
    assert.equal(p.indicativeFromUsd, item.startingUsd);
    assert.equal(p.service, item.label);
  }
});

test("blocks real personal records without echoing values", () => {
  const p = makePlan(standard({raw_personal_data: true}));
  assert.equal(p.status, "blocked");
  assert.equal(p.draftUrl, null);
});

test("blocks credentials", () => {
  assert.equal(makePlan(standard({contains_credentials: true})).status, "blocked");
});

test("blocks non-synthetic input", () => {
  assert.equal(makePlan(standard({data_is_synthetic: false})).status, "blocked");
});

test("blocks extra keys and never reflects their contents", () => {
  const p = makePlan(standard({apiKey: "TEST_SECRET_DO_NOT_ECHO"}));
  assert.equal(p.status, "blocked");
  assert.ok(!JSON.stringify(p).includes("TEST_SECRET_DO_NOT_ECHO"));
});

test("rejects a missing boolean safety confirmation", () => {
  assert.equal(makePlan(standard({data_is_synthetic: undefined})).status, "invalid");
});

test("rejects invalid task", () => {
  assert.equal(makePlan(standard({task_type: "private_agent_access"})).status, "invalid");
});

test("rejects decimal, negative and huge volumes", () => {
  for (const n of [-1, 1.5, NaN, Infinity, 10000001, 999999999999999]) {
    assert.equal(makePlan(standard({approximate_records:n})).status, "invalid");
  }
});

test("accepts zero and omitted count without inventing volume", () => {
  for (const n of [0, null]) {
    const p = makePlan(standard({approximate_records:n}));
    assert.equal(p.status, "ready");
    assert.ok(p.draftUrl.startsWith("mailto:"));
  }
});

test("requires a literal acceptance boolean", () => {
  assert.equal(makePlan(standard({acceptance_criteria_defined:"yes"})).status, "invalid");
});

test("rejects non-object input", () => {
  assert.equal(makePlan("please charge my card").status, "invalid");
  assert.equal(makePlan(null).status, "invalid");
});

test("does not include synthetic raw values or a payment claim", () => {
  const p = makePlan(standard());
  const body = decodeURIComponent(p.draftUrl.split("&body=")[1]);
  assert.ok(body.includes("No raw customer records"));
  assert.ok(body.includes("human"));
  assert.ok(!body.includes("Payment received"));
  assert.ok(!body.includes("Meeting booked"));
});

test("never sends network calls or stores customer data", () => {
  const source = require("node:fs").readFileSync(require("node:path").join(__dirname, "page.js"), "utf8");
  assert.doesNotMatch(source, /\bfetch\s*\(|XMLHttpRequest|localStorage\s*\.|sessionStorage\s*\.|navigator\.sendBeacon/);
});

test("static planner forbids form posts and third-party scripts", () => {
  const html = require("node:fs").readFileSync(require("node:path").join(__dirname, "index.html"), "utf8");
  assert.ok(html.includes("connect-src 'none'"));
  assert.ok(html.includes("form-action 'none'"));
  assert.ok(html.includes('<script src="./logic.js" defer></script>'));
  assert.ok(html.includes('<script src="./page.js" defer></script>'));
  assert.doesNotMatch(html, /<iframe\b|<form[^>]+action=|googletagmanager|google-analytics\.com|stripe\.com/i);
});
