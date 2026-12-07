/* C11: local-only metadata quote planner, no network/upload/storage/auto-send.
 * Never accept a raw CSV, invoice, customer example, email address or secret.
 * Browser: MiraPilotScope; Node: require for deterministic tests.
 */
(function (root) {
  "use strict";
  const SCHEMA = "mira.c11.synthetic_six_field_intake.v1";
  const MAX_COLUMNS = 20;
  const MAX_ROWS = 500;
  const BUDGETS = Object.freeze(["under29", "29to48", "49to98", "99plus", "unsure"]);
  const OUTPUTS = Object.freeze(["issue_report", "corrected_csv", "summary_json"]);
  const PILOTS = Object.freeze(["none", "csv29", "invoice49"]);
  const FORBIDDEN = /(?:password|passwd|secret|token|api_key|ssn|iban|credit|card_number|private_key|bank_account)/i;
  const HEADER = /^[A-Za-z][A-Za-z0-9_]{0,23}$/;
  const SUBJECTS = Object.freeze({
    csv29: "USD 29 CSV import rescue pilot",
    invoice49: "USD 49 Invoice CSV validation pilot"
  });
  const PLACEHOLDER = Object.freeze({
    headers: "sku,date,amount", count: "20", output: "issue_report",
    permission: true, deadline: "2027-01-15", budget: "49to98", pilot: "none"
  });
  function err(code, message) { return { code, message }; }

  function dateNumber(iso) {
    if (typeof iso !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(iso)) return null;
    const [y, m, d] = iso.split("-").map(Number);
    if (y < 2020 || y > 2100 || m < 1 || m > 12 || d < 1 || d > 31) return null;
    const utc = Date.UTC(y, m - 1, d);
    const value = new Date(utc);
    if (value.getUTCFullYear() !== y || value.getUTCMonth() !== m - 1 || value.getUTCDate() !== d) return null;
    return utc / 86400000;
  }
  function localToday(now) {
    const d = now instanceof Date ? now : new Date();
    const y = String(d.getFullYear()).padStart(4, "0");
    const m = String(d.getMonth() + 1).padStart(2, "0");
    const day = String(d.getDate()).padStart(2, "0");
    return y + "-" + m + "-" + day;
  }
  function validate(data, todayISO) {
    const errors = [];
    if (!data || typeof data !== "object" || Array.isArray(data)) {
      return { status: "HOLD", errors: [err("INPUT_SCHEMA", "Six constrained fields and an optional pilot are required.")], safe: null };
    }
    const headerText = data.headers;
    let headers = [];
    if (typeof headerText !== "string" || headerText.length > 160 || !headerText.trim()) {
      errors.push(err("HEADERS_REQUIRED", "Enter only invented column names, never cell data."));
    } else {
      headers = headerText.split(",").map(x => x.trim());
      if (headers.length > MAX_COLUMNS || headers.some(x => !HEADER.test(x)) ||
          new Set(headers.map(x => x.toLowerCase())).size !== headers.length ||
          FORBIDDEN.test(headerText)) {
        errors.push(err("UNSAFE_HEADERS", "Use 1–20 unique generic header labels (letters, digits, underscores), not private or confidential schema."));
      }
    }
    const count = data.count;
    if (typeof count !== "string" || !/^[1-9]\d{0,2}$/.test(count) || Number(count) > MAX_ROWS) {
      errors.push(err("ROW_LIMIT", "Enter an estimated count of 1–500 rows, not sample rows."));
    }
    if (!OUTPUTS.includes(data.output)) {
      errors.push(err("OUTPUT_REQUIRED", "Choose one allowed deliverable type."));
    }
    if (data.permission !== true) {
      errors.push(err("PERMISSION_UNVERIFIED", "Confirm permission to discuss only safe metadata before preparing a draft."));
    }
    const base = dateNumber(todayISO);
    const due = dateNumber(data.deadline);
    if (base === null || due === null || due < base || due - base > 180) {
      errors.push(err("DEADLINE_INVALID", "Choose a real date from today through 180 days ahead."));
    }
    if (!BUDGETS.includes(data.budget)) {
      errors.push(err("BUDGET_REQUIRED", "Select a non-sensitive, approximate budget range."));
    }
    if (!PILOTS.includes(data.pilot)) {
      errors.push(err("PILOT_OPTION_INVALID", "Explicitly choose preview only or one pilot."));
    } else if (data.pilot === "csv29" && ["under29", "unsure"].includes(data.budget)) {
      errors.push(err("BUDGET_BELOW_29", "The optional USD 29 pilot requires a budget of at least USD 29."));
    } else if (data.pilot === "invoice49") {
      if (!["49to98", "99plus"].includes(data.budget)) {
        errors.push(err("BUDGET_BELOW_49", "The optional USD 49 pilot requires a budget of at least USD 49."));
      }
      if (data.output === "corrected_csv") {
        errors.push(err("INVOICE_VALIDATION_ONLY", "The USD 49 invoice scope provides diagnostics, not automatic corrections."));
      }
    }
    if (errors.length) return { status: "HOLD", errors, safe: null };
    return {
      status: data.pilot === "none" ? "LOCAL_PREVIEW_ONLY" : "OPTIONAL_EMAIL_DRAFT_READY",
      errors: [],
      safe: {
        headers: headers.join(","), count: Number(count), output: data.output,
        permission: "self_attested_not_verified",
        deadline: data.deadline, budget: data.budget, pilot: data.pilot
      }
    };
  }
  function prepare(data, todayISO) {
    const result = validate(data, todayISO);
    if (result.errors.length) return { status: "HOLD", errors: result.errors, summary: "", mailto: null };
    const x = result.safe;
    const service = x.pilot === "csv29" ? "OPTIONAL USD 29 CSV import-rescue test pilot" :
                    x.pilot === "invoice49" ? "OPTIONAL USD 49 invoice CSV validation test pilot" :
                    "PREVIEW ONLY — NO PAID PILOT SELECTED";
    const lines = [
      "Mira Val — locally prepared, unsubmitted metadata-only draft",
      "Requested route: " + service,
      "Header names only (fictional/generic): " + x.headers,
      "Approximate row count: " + x.count,
      "Expected output: " + x.output,
      "Permission: self-attested to discuss metadata ONLY (not independently verified)",
      "Requested deadline: " + x.deadline,
      "Budget category: " + x.budget,
      "No real customer records, CSV rows, invoices, passwords, contact details or files are included.",
      "Scope and price require written confirmation, verified permissions, and a funded or protected milestone.",
      "No results, timeline, availability or payment is guaranteed.",
      "This local page sends nothing. The visitor must deliberately open, review and send any email separately."
    ];
    const summary = lines.join("\n");
    if (x.pilot === "none") return { status: result.status, errors: [], summary, mailto: null };
    const href = "mailto:miravaloff@gmail.com?subject=" +
       encodeURIComponent(SUBJECTS[x.pilot]) +
       "&body=" + encodeURIComponent(summary);
    return { status: result.status, errors: [], summary, mailto: href };
  }
  const api = Object.freeze({ SCHEMA, MAX_COLUMNS, MAX_ROWS, PLACEHOLDER,
    BUDGETS, PILOTS, OUTPUTS, SUBJECTS, localToday, dateNumber, validate, prepare });
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (root && typeof window !== "undefined") root.MiraPilotScope = api;
})(typeof window !== "undefined" ? window : null);
