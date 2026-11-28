/* Mira Val public metadata-only intake. No network requests, storage or credentials. */
(function (root, factory) {
  "use strict";
  const api = factory();
  if (typeof module === "object" && module.exports) module.exports = api;
  if (root) root.MiraIntake = api;
})(typeof window !== "undefined" ? window : null, function () {
  "use strict";
  const EMAIL = "miravaloff@gmail.com";
  const SERVICES = Object.freeze({
    csv_audit: Object.freeze({label: "CSV / JSON quality audit", startingUsd: 49}),
    crm_reconciliation: Object.freeze({label: "CRM contact reconciliation", startingUsd: 149}),
    webhook_qa: Object.freeze({label: "Synthetic webhook / retry QA", startingUsd: 199})
  });
  const FIELDS = new Set(["task_type", "approximate_records", "data_is_synthetic", "raw_personal_data", "contains_credentials", "acceptance_criteria_defined"]);
  const hold = (status, message) => ({status, message, humanApprovalRequired: true, draftUrl: null});

  function makePlan(input) {
    if (!input || typeof input !== "object" || Array.isArray(input)) return hold("invalid", "Only the named metadata fields are accepted.");
    if (Object.keys(input).some(k => !FIELDS.has(k))) return hold("blocked", "Unexpected fields are blocked. Never paste private records or credentials.");
    for (const flag of ["data_is_synthetic", "raw_personal_data", "contains_credentials"]) {
      if (typeof input[flag] !== "boolean") return hold("invalid", "Confirm the synthetic-data and sensitive-input flags.");
    }
    if (input.contains_credentials || input.raw_personal_data) return hold("blocked", "Remove all customer records and credentials. Use synthetic examples only.");
    if (!input.data_is_synthetic) return hold("blocked", "Prepare a fully synthetic example before describing or sharing data.");
    const service = SERVICES[input.task_type];
    if (!service) return hold("invalid", "Select one of the listed pilot services.");
    const count = input.approximate_records;
    if (count !== null && (!Number.isSafeInteger(count) || count < 0 || count > 10000000)) return hold("invalid", "Approximate volume must be an integer from 0 to 10,000,000.");
    const acceptance = input.acceptance_criteria_defined;
    if (typeof acceptance !== "boolean") return hold("invalid", "Specify whether acceptance criteria have been defined.");

    const lines = [
      "Hello Mira Val,",
      "",
      "Please review this metadata-only enquiry for a human-approved pilot:",
      "Service: " + service.label,
      "Approximate synthetic rows/events: " + (count === null ? "Not yet specified" : count),
      "Acceptance criteria already defined: " + (acceptance ? "Yes" : "No"),
      "",
      "No raw customer records, passwords, private URLs or API tokens are included.",
      "Please confirm scope, acceptance criteria, availability, non-binding price and an approved payment route before any work.",
      "",
      "Thank you."
    ];
    const subject = "Mira Val pilot enquiry — " + service.label;
    const draftUrl = "mailto:" + EMAIL + "?subject=" + encodeURIComponent(subject) + "&body=" + encodeURIComponent(lines.join("\n"));
    return {
      status: "ready", message: "A draft is ready in your own email app. No data has been transmitted by this page.",
      service: service.label, indicativeFromUsd: service.startingUsd,
      humanApprovalRequired: true, draftUrl
    };
  }
  return Object.freeze({makePlan, SERVICES, EMAIL});
});
