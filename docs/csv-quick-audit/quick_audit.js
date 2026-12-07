/* C10: local-only CSV audit for fictional SYN-### rows.
   Standard JavaScript, no uploads/network, no storage, no file reads.
   Browser global MiraCsvQuickAudit; Node commonjs for deterministic tests.
*/
(function (root) {
  "use strict";
  const HEADERS = Object.freeze(["sku", "date", "amount"]);
  const MAX_ROWS = 20;
  const MAX_CHARS = 4096;
  const MAX_COLUMNS = 8;
  const EXAMPLE = [
    "sku,date,amount",
    "SYN-001,2026-03-01,10.00",
    "SYN-002,2026-02-29,9.99",
    "SYN-003,2026-03-05,abc",
    "SYN-004,2026-03-06,5",
    "SYN-001,2026-03-07,4.50",
    "SYN-005,2026-03-08,"
  ].join("\n");

  function stop(code, message) {
    return { status: "HOLD", rows: 0, checks: 0,
      findings: [{ line: 0, code: code, message: message }],
      syntheticOnly: true, networkRequests: 0, uploadPerformed: false };
  }

  function parseCSV(raw) {
    if (typeof raw !== "string") {
      return { error: "TEXT_REQUIRED" };
    }
    if (raw.length > MAX_CHARS) {
      return { error: "MAX_4096_CHARACTERS" };
    }
    if (/[\u0000-\u0008\u000B\u000C\u000E-\u001F]/.test(raw)) {
      return { error: "UNSAFE_CONTROL_CHARACTER" };
    }
    let text = raw.charCodeAt(0) === 0xFEFF ? raw.slice(1) : raw;
    const records = [];
    let fields = [];
    let field = "";
    let quoted = false;
    let closed = false;
    let startOfField = true;
    let line = 1;
    let recordStart = 1;
    let saw = false;

    function fieldDone() {
      fields.push(field);
      if (fields.length > MAX_COLUMNS) return false;
      field = "";
      closed = false;
      startOfField = true;
      return true;
    }
    function rowDone() {
      if (!fieldDone()) return false;
      // Do not ignore empty interior records or silently drop column mismatches.
      records.push({ line: recordStart, cells: fields });
      fields = [];
      recordStart = line + 1;
      if (records.length > MAX_ROWS + 1) return false;
      return true;
    }
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      saw = true;
      if (quoted) {
        if (c === '"') {
          if (text[i + 1] === '"') { field += '"'; i++; }
          else { quoted = false; closed = true; }
        } else if (c === "\n" || c === "\r") {
          return { error: "MULTILINE_FIELD_NOT_SUPPORTED" };
        } else { field += c; }
        if (field.length > 200) return { error: "CELL_TOO_LONG" };
        continue;
      }
      if (closed && c !== "," && c !== "\n" && c !== "\r") {
        return { error: "TEXT_AFTER_QUOTED_CELL" };
      }
      if (c === '"') {
        if (!startOfField || closed) return { error: "MISPLACED_QUOTE" };
        quoted = true;
        startOfField = false;
      } else if (c === ",") {
        if (!fieldDone()) return { error: "TOO_MANY_COLUMNS" };
      } else if (c === "\n" || c === "\r") {
        if (c === "\r" && text[i + 1] === "\n") i++;
        if (!rowDone()) return { error: "TOO_MANY_ROWS_OR_COLUMNS" };
        line++;
      } else {
        field += c;
        startOfField = false;
      }
      if (field.length > 200) return { error: "CELL_TOO_LONG" };
    }
    if (quoted) return { error: "UNCLOSED_QUOTE" };
    if (field.length || fields.length || (saw && !/[\n\r]$/.test(text))) {
      if (!rowDone()) return { error: "TOO_MANY_ROWS_OR_COLUMNS" };
    }
    return { records: records };
  }

  function validISODate(raw) {
    if (!/^\d{4}-\d{2}-\d{2}$/.test(raw)) return false;
    const parts = raw.split("-").map(Number);
    const y = parts[0], m = parts[1], d = parts[2];
    if (y < 2000 || y > 2099 || m < 1 || m > 12 || d < 1) return false;
    const days = new Date(Date.UTC(y, m, 0)).getUTCDate();
    return d <= days;
  }

  function validAmount(raw) {
    // Decimal monetary amount, positive, at most four integral digits, 2 decimals.
    return /^(?:0|[1-9]\d{0,3})(?:\.\d{1,2})?$/.test(raw) &&
      Number(raw) > 0;
  }

  function analyze(raw) {
    const parsed = parseCSV(raw);
    if (parsed.error) return stop(parsed.error, "Use only a small, syntactically valid fictional CSV.");
    const records = parsed.records;
    if (records.length === 0) return stop("EMPTY_CSV", "Choose Load fictional sample to begin.");
    if (records.length - 1 > MAX_ROWS) {
      return stop("MAX_20_DATA_ROWS", "This demo is limited to 20 fictional data rows.");
    }
    const header = records[0].cells.map(v => v.trim().toLowerCase());
    const missing = HEADERS.filter(h => !header.includes(h));
    const unique = new Set(header);
    if (missing.length || unique.size !== header.length || header.length !== HEADERS.length) {
      const issues = [];
      if (missing.length) issues.push({ line: 1, code: "MISSING_HEADER", message: "Expected exactly sku, date, amount (one or more are missing)." });
      if (unique.size !== header.length) issues.push({ line: 1, code: "DUPLICATE_HEADER", message: "A column name is repeated." });
      if (header.length !== HEADERS.length) issues.push({ line: 1, code: "UNEXPECTED_HEADER", message: "Only the three agreed fictional columns are allowed." });
      return { status: "HOLD", rows: 0, checks: 0, findings: issues,
        syntheticOnly: true, networkRequests: 0, uploadPerformed: false };
    }
    if (!records[1]) return stop("NO_DATA_ROWS", "Add at least one fictional product row.");

    const indexes = HEADERS.map(h => header.indexOf(h));
    const rows = records.slice(1);
    // Fail closed on any nonfictional SKU before analyzing or displaying other cells.
    if (rows.some(r => r.cells.length !== header.length || !/^SYN-\d{3}$/.test(r.cells[indexes[0]].trim()))) {
      return stop("FICTIONAL_ROWS_ONLY", "Only SYN-001-style invented identifiers and three columns are permitted.");
    }
    const findings = [];
    const positions = new Map();
    function issue(line, code, message) { findings.push({ line, code, message }); }
    for (const row of rows) {
      const sku = row.cells[indexes[0]].trim();
      const date = row.cells[indexes[1]].trim();
      const amount = row.cells[indexes[2]].trim();
      if (!positions.has(sku)) positions.set(sku, []);
      positions.get(sku).push(row.line);
      if (!date) issue(row.line, "MISSING_DATE", "Date is blank.");
      else if (!validISODate(date)) issue(row.line, "INVALID_DATE", "Use a real YYYY-MM-DD date between 2000 and 2099.");
      if (!amount) issue(row.line, "MISSING_AMOUNT", "Amount is blank.");
      else if (!validAmount(amount)) issue(row.line, "INVALID_AMOUNT", "Use a positive decimal with at most two cent digits.");
    }
    for (const lines of positions.values()) {
      if (lines.length > 1) {
        for (const line of lines) issue(line, "DUPLICATE_SKU", "This fictional SKU appears on multiple rows.");
      }
    }
    findings.sort((a, b) => a.line - b.line || a.code.localeCompare(b.code));
    return {
      status: findings.length ? "REVIEW_FICTIONAL_SAMPLE" : "SYNTHETIC_CHECKS_PASS",
      rows: rows.length, checks: rows.length * 3,
      findings, syntheticOnly: true, networkRequests: 0,
      uploadPerformed: false, buyerVerified: false,
      workMayStart: false, realWorldAccuracyGuaranteed: false
    };
  }
  const api = Object.freeze({ analyze, parseCSV, validISODate, validAmount,
    HEADERS, MAX_ROWS, MAX_CHARS, EXAMPLE });
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (root && typeof window !== "undefined") root.MiraCsvQuickAudit = api;
})(typeof window !== "undefined" ? window : null);
