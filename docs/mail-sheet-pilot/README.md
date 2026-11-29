# Mail-to-Sheet — static browser preview

An original, synthetic-only GitHub Pages demonstration for the adjacent tested Python tool at:

https://github.com/helgephoenix/mira-val-python-data-quality/tree/main/mail-sheet-pilot

**This browser page is not an email parser.** It displays 12 fictional rows already exported by the offline Python program, lets a visitor filter metadata, and downloads a synthetic CSV. No file inputs, inbox login, personal messages, real customer data, third-party trackers, external JavaScript, or remote AI API are used.

## Run locally

Open index.html in Chrome or another modern browser, or host this folder as static files. Only HTML, CSS, and vanilla JavaScript are required.

Run behavior/safety tests with Node.js 18+:

    node --test test_app.cjs

The sample-data.js file is generated only from the Python demo's fictional example CSV (all text content omitted). A separate acceptance report includes a real Chrome UI Automation check: selecting Billing displays 3 fictional rows.

## Honest presentation

- 300 synthetic .eml inputs -> 294 exported rows, 6 duplicates, 0 conflicts after generator fix.
- 52 Python tests (one Windows symlink-permission skip) and 33 static JavaScript tests.
- No paid clients, actual mailbox integration, funded contract or production deployment claimed.
- The downloadable preview contains only fictional synthetic metadata.

## Site location

Target public path after GitHub Pages deployment:

https://helgephoenix.github.io/mira-val-python-data-quality/mail-sheet-pilot/

Published files belong under docs/mail-sheet-pilot/ in the public GitHub repository. The local README/acceptance evidence need not be served by Pages.
