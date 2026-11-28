# CSV Contract Validator

A dependency-free Python CLI for checking CSV files before migration, CRM import, or automation. It reads UTF-8 CSV (optional BOM), does not modify the source, and reports aggregate counts instead of raw cell values.

## Quick start

Python 3.12 or later. From the repository root:

```sh
python csv_contract/csv_contract.py example.csv --required id --required email
```

Create a synthetic example.csv:

```csv
id,email
1,example@example.org
2,
```

Expected output:

```json
{"issues": {"missing_required_value": 1}, "rows_read": 2, "valid": false}
```

Exit codes: 0 = valid; 1 = validation or decoding failure; 2 = inaccessible input or invalid CLI usage. A parsing failure may yield a partial row count. Required column names are exact and case-sensitive. Missing required values count affected rows, not individual cells. Duplicate headers, missing columns and malformed rows are reported separately. A valid result does not establish correctness of values, uniqueness of records or fitness for production import.

## Install as a command-line tool

From the repository root, using a virtual environment:

```sh
python -m pip install .
mira-csv-contract example.csv --required id --required email
```

The package has no runtime dependencies. Building from source may download setuptools. The package is not yet published to PyPI.

## Tests

```sh
cd csv_contract
python -B -m unittest -v test_csv_contract test_cli
```

No network access, credentials or paid API is needed. Use synthetic examples in issues and pull requests. MIT license (see repository root).
