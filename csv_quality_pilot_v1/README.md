# CSV Quality Pilot v1 — source-bound offline audit

A small, runnable **synthetic-data demonstration** of the CSV audit pilot offered by Mira Val. It complements the existing CSV Contract and deduplication examples; it is not evidence of previous paid client delivery.

## Run locally (Python 3.12+, standard library only)

```sh
python csv_audit.py --input sample_orders.csv --schema sample_schema.json --out demo_output
```

The example checks **5 fictional orders** and identifies **4 data-quality issues**: a duplicate order key, a nonnumeric amount, a status outside the allowed set, and a required field left empty. Results are written to `audit.json` and `report.html`. Neither output includes the input cell values.

Exit status: `0` for clean input, `2` for detected data issues, `3` for unsupported or malformed input/schema. Source and schema SHA-256 hashes appear in the JSON report.

## Quality assurance

On Windows with Python 3.12, **17 tests were executed: 16 passed, 1 skipped** (the symlink-negative test requires Windows developer symlink permissions). The tests cover delimiter detection, UTF-8 validation, numeric and duplicate checks, HTML escaping, synthetic PII omission, invalid CSV headings, and size caps.

This standalone pilot is offline, has no paid API or external account access, and uses only example addresses in the reserved `.invalid` domain. Real customer data should be supplied only through a separately agreed secure channel, after scope and payment terms are established.

For a fixed-scope enquiry, use the contact details on the repository [main page](../README.md). A proposal or demo is **not** an accepted, funded, or completed customer order.
