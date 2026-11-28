(() => {
  'use strict';

  const get = (id) => document.getElementById(id);
  const scenario = get('scenario');
  const editable = get('editable-fields');
  const request = get('request-preview');
  const response = get('response-preview');
  const status = get('run-status');
  const keys = ['name', 'email', 'message'];
  const fields = Object.fromEntries(keys.map((key) => [key, get(`lead-${key}`)]));
  const sample = Object.freeze({
    submissionId: '10000000-0000-4000-8000-000000000001',
    name: 'Avery Sample',
    email: 'avery@example.test',
    message: 'Could you review a fictional staging workflow?',
  });
  const emailPattern = /^[A-Za-z0-9_+%-]+(?:\.[A-Za-z0-9_+%-]+)*@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}$/;

  function previewEmpty(note) {
    request.textContent = 'No request preview yet.';
    response.textContent = 'No response preview yet.';
    status.textContent = note;
  }

  function showError(key, message = '') {
    const error = get(`${key}-error`);
    fields[key].setAttribute('aria-invalid', message ? 'true' : 'false');
    error.textContent = message;
    error.hidden = !message;
  }

  function syncScenario(note) {
    editable.hidden = scenario.value !== 'success';
    get('load-sample').disabled = editable.hidden;
    keys.forEach((key) => showError(key));
    previewEmpty(note);
  }

  function validate() {
    const name = fields.name.value;
    const email = fields.email.value;
    const message = fields.message.value;
    const cleanEmail = email.trim();
    const errors = {
      name: (!name.trim() || name.length > 80 || /[\u0000-\u001f\u007f-\u009f\u2028\u2029]/.test(name))
        ? 'Enter a fictional name of 1–80 characters on one line.' : '',
      email: (email.length > 254 || !emailPattern.test(cleanEmail) || cleanEmail.split('@')[0].length > 64)
        ? 'Enter a valid fictional email, such as hello@example.test.' : '',
      message: (!message.trim() || message.length > 2000 || /[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f-\u009f]/.test(message))
        ? 'Enter 1–2,000 characters of fictional text without control characters.' : '',
    };
    keys.forEach((key) => showError(key, errors[key]));
    const firstError = keys.find((key) => errors[key]);
    if (firstError) {
      previewEmpty('Simulation not run. Check the highlighted fields.');
      fields[firstError].focus();
      return null;
    }
    return {submissionId: sample.submissionId, name: name.trim(),
      email: cleanEmail, message: message.replace(/\r\n?/g, '\n').trim()};
  }

  function showResult(body, result, note) {
    request.textContent = JSON.stringify(body, null, 2);
    response.textContent = JSON.stringify(result, null, 2);
    status.textContent = note;
  }

  get('run-simulation').addEventListener('click', () => {
    switch (scenario.value) {
      case 'success': {
        const body = validate();
        if (body) showResult(body, {ok: true, code: 'validated', submissionId: body.submissionId},
          'Simulated 200: fields validated; nothing was saved or sent.');
        break;
      }
      case 'bad-body':
        showResult([], {ok: false, code: 'invalid_body'},
          'Simulated 400: the JSON body must be an object, not an array.');
        break;
      case 'bad-fields':
        showResult({...sample, email: 'not-an-email'}, {ok: false, code: 'invalid_fields', fields: ['email']},
          'Simulated 422: the body shape is valid but the email field is not.');
        break;
      default:
        previewEmpty('Choose a response scenario.');
    }
  });

  get('load-sample').addEventListener('click', () => {
    scenario.value = 'success';
    keys.forEach((key) => { fields[key].value = sample[key]; });
    syncScenario('Fictional sample loaded. Run the simulation to inspect it.');
    fields.name.focus();
  });
  get('clear-simulation').addEventListener('click', () => {
    scenario.value = 'success';
    keys.forEach((key) => { fields[key].value = ''; });
    syncScenario('Sample inputs and previews cleared.');
    fields.name.focus();
  });
  scenario.addEventListener('change', () => syncScenario('Scenario changed. Run the simulation to inspect it.'));
  keys.forEach((key) => fields[key].addEventListener('input', () => {
    showError(key);
    // Avoid a live-region announcement on every keystroke.
    const note = 'Inputs changed. Run the simulation to refresh the preview.';
    if (status.textContent !== note) previewEmpty(note);
  }));
  syncScenario('Ready. No request sent.');
  get('sim-controls').disabled = false;
  get('sim-unavailable').hidden = true;
})();
