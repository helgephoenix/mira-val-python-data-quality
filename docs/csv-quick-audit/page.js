/* C10 browser-only UI, no fetch, XHR, storage, analytics or remote assets. */
(function () {
  "use strict";
  const core = window.MiraCsvQuickAudit;
  const input = document.getElementById("csv-input");
  const load = document.getElementById("sample-button");
  const run = document.getElementById("audit-button");
  const clear = document.getElementById("clear-button");
  const status = document.getElementById("status");
  const counts = document.getElementById("counts");
  const body = document.getElementById("issue-rows");

  function emptyReport(message) {
    status.textContent = message;
    counts.textContent = "Only line numbers and issue codes are displayed. No original cell values appear.";
    body.replaceChildren();
    const row = document.createElement("tr");
    const cell = document.createElement("td");
    cell.colSpan = 3;
    cell.textContent = "No audit results.";
    row.appendChild(cell);
    body.appendChild(row);
  }
  load.addEventListener("click", function () {
    input.value = core.EXAMPLE;
    emptyReport("Fictional sample loaded. Choose Audit locally to inspect it.");
    input.focus();
  });
  clear.addEventListener("click", function () {
    input.value = "";
    emptyReport("Input and results cleared from this page.");
    input.focus();
  });
  run.addEventListener("click", function () {
    const report = core.analyze(input.value);
    status.textContent = report.status === "HOLD"
      ? "HOLD — invalid, over-limit, or non-fictional input. Do not enter real records."
      : report.findings.length
        ? "Review this fictional sample: " + report.findings.length + " finding(s). No rows were changed."
        : "Synthetic checks passed. This is not a production data guarantee.";
    counts.textContent = report.rows + " fictional data row(s), " +
      report.findings.length + " finding(s). No uploads, orders, or messages sent.";
    body.replaceChildren();
    if (!report.findings.length) {
      const row = document.createElement("tr");
      const cell = document.createElement("td");
      cell.colSpan = 3;
      cell.textContent = "No issues found under the narrow synthetic rules.";
      row.appendChild(cell);
      body.appendChild(row);
    }
    for (const finding of report.findings) {
      const row = document.createElement("tr");
      for (const value of [finding.line || "—", finding.code, finding.message]) {
        const cell = document.createElement("td");
        cell.textContent = String(value); // render only issue metadata, never input cell data
        row.appendChild(cell);
      }
      body.appendChild(row);
    }
  });
  emptyReport("No data processed. Load the fictional example to see a sample audit.");
})();
