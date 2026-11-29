"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");
const root = __dirname;
const source = fs.readFileSync(path.join(root, "app.js"), "utf8");
const html = fs.readFileSync(path.join(root, "index.html"), "utf8");
const css = fs.readFileSync(path.join(root, "styles.css"), "utf8");
const dataSource = fs.readFileSync(path.join(root, "sample-data.js"), "utf8");
const sandbox = { window: {} };
vm.runInNewContext(dataSource, sandbox, { filename: "sample-data.js", timeout: 1000 });
const sample = sandbox.window.MIRA_MAIL_SHEET_SAMPLE;
const f = require("./app.js");

test("sample contains exactly 12 fictional rows", () => {
  assert.equal(sample.safety, "SYNTHETIC_EMAILS_ONLY_NOT_REAL_CLIENT_DATA");
  assert.equal(sample.rows.length, 12);
  assert.equal(sample.audit.rows_exported, 12);
});
test("default body and subject omitted in all records", () => {
  for (const r of sample.rows) {
    assert.equal(r.subject, "[OMITTED]");
    assert.equal(r.excerpt, "[OMITTED]");
  }
});
test("source data has no raw email addresses", () => {
  assert.doesNotMatch(dataSource, /[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}/);
});
test("source case IDs are distinct", () => {
  assert.equal(new Set(sample.rows.map(x => x.case_id)).size, 12);
});
test("headers match tested Python CSV schema", () => {
  assert.deepEqual(f.CSV_COLUMNS,
    ["case_id", "received_utc", "sender_ref", "category", "priority",
      "has_attachment", "body_chars", "subject", "excerpt", "review_flags"]);
});
test("all selector returns full fictional sample", () => {
  assert.equal(f.filterRows(sample.rows, { category: "all" }).length, 12);
});
test("billing category filtered correctly", () => {
  const result = f.filterRows(sample.rows, { category: "billing" });
  assert.ok(result.length > 0);
  assert.ok(result.every(x => x.category === "billing"));
});
test("support category filtered correctly", () => {
  const result = f.filterRows(sample.rows, { category: "support" });
  assert.ok(result.every(x => x.category === "support"));
});
test("priority filter only high", () => {
  const result = f.filterRows(sample.rows, { priority: "high" });
  assert.ok(result.every(x => x.priority === "high"));
});
test("case ID search is case insensitive", () => {
  const caseId = sample.rows[0].case_id.toUpperCase();
  assert.equal(f.filterRows(sample.rows, { query: caseId }).length, 1);
});
test("category search is case insensitive", () => {
  const result = f.filterRows(sample.rows, { query: "BILLING" });
  assert.ok(result.every(x => x.category === "billing"));
});
test("nonmatching query returns empty", () => {
  assert.equal(f.filterRows(sample.rows, { query: "not-in-this-fake-data" }).length, 0);
});
test("input array is not mutated", () => {
  const before = JSON.stringify(sample.rows);
  f.filterRows(sample.rows, { category: "billing" });
  assert.equal(JSON.stringify(sample.rows), before);
});
test("reject invalid rows type", () => {
  assert.throws(() => f.filterRows(null), TypeError);
  assert.throws(() => f.toCsv({}), TypeError);
});
test("summary counts real synthetic flags", () => {
  const result = f.summarize(sample.rows);
  assert.equal(result.total, 12);
  assert.equal(result.attachments, 1);
  assert.ok(result.review >= 1);
});
test("CSV column count is 10", () => {
  const s = f.toCsv(sample.rows);
  const header = s.split("\r\n")[0];
  assert.equal(header.split(",").length, 10);
});
test("CSV row count matches filtered table", () => {
  const selected = f.filterRows(sample.rows, { category: "billing" });
  const s = f.toCsv(selected);
  assert.equal(s.trimEnd().split("\r\n").length, selected.length + 1);
});
test("CSV double quotes are escaped", () => {
  assert.equal(f.csvCell('a "quoted" value'), '"a ""quoted"" value"');
});
test("CSV commas are quoted", () => {
  assert.equal(f.csvCell("alpha,beta"), '"alpha,beta"');
});
test("CSV line breaks are quoted", () => {
  assert.equal(f.csvCell("a\nb"), '"a\nb"');
});
test("CSV formula injection equals is neutralized", () => {
  assert.equal(f.csvCell("=HYPERLINK(...)"), "'=HYPERLINK(...)");
});
test("CSV formula injection plus is neutralized", () => {
  assert.equal(f.csvCell("+SUM(1,1)"), "\"'+SUM(1,1)\"");
});
test("CSV formula injection minus is neutralized", () => {
  assert.equal(f.csvCell("-1+2"), "'-1+2");
});
test("CSV formula injection at is neutralized", () => {
  assert.equal(f.csvCell("@SUM(A:A)"), "'@SUM(A:A)");
});
test("non-injection value left unchanged", () => {
  assert.equal(f.csvCell("Billing"), "Billing");
});
test("HTML declares viewport and English language", () => {
  assert.match(html, /<html lang="en">/);
  assert.match(html, /name="viewport"/);
});
test("HTML has accessible semantic table", () => {
  assert.match(html, /<table>/);
  assert.match(html, /<th scope="col">/);
  assert.match(html, /id="table-body"/);
  assert.match(html, /aria-live="polite"/);
});
test("HTML links to public source", () => {
  assert.match(html, /helgephoenix\/mira-val-python-data-quality\/tree\/main\/mail-sheet-pilot/);
});
test("HTML refuses customer file uploads and external API integrations", () => {
  assert.doesNotMatch(html, /type=["']file["']/i);
  assert.doesNotMatch(source, /\bfetch\s*\(|XMLHttpRequest|WebSocket|sendBeacon/);
});
test("HTML includes no third-party trackers or scripts", () => {
  assert.doesNotMatch(html, /google-analytics|googletagmanager|hotjar|mixpanel/i);
  const srcs = [...html.matchAll(/<script\b[^>]*src="([^"]+)"/g)].map(x => x[1]);
  assert.deepEqual(srcs, ["./sample-data.js", "./app.js"]);
});
test("HTML enforces self-hosted scripts and no network connections", () => {
  assert.match(html, /script-src 'self'/);
  assert.match(html, /connect-src 'none'/);
});
test("CSS has focus visible and responsive breakpoints", () => {
  assert.match(css, /:focus-visible/);
  assert.match(css, /@media\(max-width:640px\)/);
});
test("No paid client case study represented", () => {
  assert.match(html, /No paid client history/);
  assert.match(html, /No customer data/);
});
