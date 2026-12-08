/* C11: no-backend local UI, email opt-in is an explicit separate click. */
(function () {
  "use strict";
  const core = window.MiraPilotScope;
  const form = document.getElementById("scope-form");
  const headers = document.getElementById("headers");
  const count = document.getElementById("count");
  const output = document.getElementById("output");
  const permission = document.getElementById("permission");
  const deadline = document.getElementById("deadline");
  const budget = document.getElementById("budget");
  const status = document.getElementById("status");
  const errors = document.getElementById("errors");
  const preview = document.getElementById("preview");
  const link = document.getElementById("email-link");
  function today() { return core.localToday(); }
  deadline.min = today();
  function pilotSelection() {
    const checked = form.querySelector('input[name="pilot"]:checked');
    return checked ? checked.value : "none";
  }
  function values() {
    return {
      headers: headers.value, count: String(count.value), output: output.value,
      permission: permission.checked, deadline: deadline.value,
      budget: budget.value, pilot: pilotSelection()
    };
  }
  function clearDraft(message) {
    status.textContent = message;
    errors.replaceChildren();
    preview.textContent = "No draft prepared.";
    link.removeAttribute("href");
    link.hidden = true;
  }
  function render() {
    const result = core.prepare(values(), today());
    errors.replaceChildren();
    link.removeAttribute("href");
    link.hidden = true;
    if (result.errors.length) {
      preview.textContent = "No safe draft generated.";
      status.textContent = "HOLD — complete the six allowed requirements. Nothing was sent.";
      for (const e of result.errors) {
        const li = document.createElement("li");
        li.textContent = e.code + ": " + e.message;
        errors.appendChild(li);
      }
      return;
    }
    preview.textContent = result.summary; // validated generic metadata only; never HTML markup
    if (result.mailto) {
      link.setAttribute("href", result.mailto);
      link.hidden = false;
      status.textContent = "Local draft prepared. Nothing sent. Review before independently opening your email application.";
    } else {
      status.textContent = "Local preview only. No paid pilot selected and no email draft link created.";
    }
  }
  document.getElementById("prepare-button").addEventListener("click", render);
  document.getElementById("example-button").addEventListener("click", function () {
    const x = core.PLACEHOLDER;
    headers.value = x.headers;
    count.value = x.count;
    output.value = x.output;
    permission.checked = x.permission;
    deadline.value = x.deadline < today() ? today() : x.deadline;
    budget.value = x.budget;
    const radio = form.querySelector('input[name="pilot"][value="none"]');
    radio.checked = true; // a sample never opts the visitor into a paid pilot
    clearDraft("Fictional example filled. No message drafted or sent.");
    headers.focus();
  });
  document.getElementById("clear-button").addEventListener("click", function () {
    form.reset();
    clearDraft("All on-page fields and draft cleared. No data stored or sent.");
    headers.focus();
  });
  form.addEventListener("submit", function (event) {
    event.preventDefault(); // keyboard Enter never posts even if form-action is disabled
    render();
  });
  // S19: a prepared mailto must never outlive the form data it validated.
  // Both events bubble from input, select and radio controls; no auto-send.
  function invalidateDraftOnEdit() {
    clearDraft("Answers changed. Prepare a new locally validated draft. Nothing sent.");
  }
  form.addEventListener("input", invalidateDraftOnEdit);
  form.addEventListener("change", invalidateDraftOnEdit);
  clearDraft("Nothing processed or sent. Complete six fields or load the invented example.");
})();
