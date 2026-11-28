---
name: csv-contract-check
description: Validate an authorized local CSV for structural errors and missing required fields without reporting raw cell contents.
---

# CSV contract check

Use before a CSV import, transformation, or migration. Ask for the expected exact column names if they are not specified. Use synthetic examples unless real data access is authorized.

From the repository root, run:
    python csv_contract/csv_contract.py input.csv --required id

Repeat --required for each mandatory column. Report only aggregate issue counts; never upload the CSV or include raw cells in reports. Do not modify the source file. Exit 0 means valid, 1 means invalid, 2 means inaccessible.

Run tests from csv_contract with python -m unittest -v. The checker supports UTF-8 CSV, exact header matching and quoted multiline fields; it does not infer types, detect duplicate records, or repair data. After a parsing error, the row count is partial. A valid report is not proof that a dataset is accurate or safe for import.

For public contributions use synthetic fixtures and disclose AI assistance where required by maintainers.
