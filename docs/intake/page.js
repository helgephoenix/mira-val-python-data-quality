/* No telemetry, network, localStorage or remote form submission. */
(function () {
  "use strict";
  const form = document.getElementById("intake");
  const result = document.getElementById("result");
  const emailDraft = document.getElementById("emailDraft");
  if (!form || !result || !emailDraft || !window.MiraIntake) return;

  function renderStatus(text, ready) {
    result.textContent = text;
    emailDraft.hidden = !ready;
    if (!ready) emailDraft.removeAttribute("href");
  }

  form.addEventListener("submit", function (event) {
    event.preventDefault();
    const raw = document.getElementById("volume").value.trim();
    const number = raw === "" ? null : Number(raw);
    const input = {
      task_type: document.getElementById("service").value,
      approximate_records: number,
      data_is_synthetic: document.getElementById("synthetic").checked,
      raw_personal_data: document.getElementById("personal").checked,
      contains_credentials: document.getElementById("credentials").checked,
      acceptance_criteria_defined: document.getElementById("criteria").value === "yes"
    };
    if (document.getElementById("criteria").value === "") {
      renderStatus("Choose whether acceptance criteria already exist.", false);
      return;
    }
    const plan = window.MiraIntake.makePlan(input);
    if (plan.status !== "ready") {
      renderStatus(plan.message, false);
      return;
    }
    const price = "Indicative starting price: $" + plan.indicativeFromUsd +
      ". Not a firm quote or delivery commitment. ";
    emailDraft.setAttribute("href", plan.draftUrl);
    renderStatus(price + plan.message + " Human approval is required.", true);
  });
}());
