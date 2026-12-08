# Mira Val | Offline XLSX inconsistency audit

**Working demo, not a prior customer delivery.** Python 3.12 standard library only. This package contains one original, wholly fictional 25-row workbook bundled inside the pinned A40 synthetic proof ZIP, an offline read-only XLSX inspector, and tests.

## What it does

Run `python -B mira_xlsx_audit.py path/to/authorized.xlsx` to print a JSON audit to stdout. The tool reads the **first** worksheet only. It conservatively flags cells with leading/trailing whitespace, mixed text/numeric cells within a column, mixed ISO versus day/month/year strings, and formulas that require independent review. It does **not** make corrections, execute formulas, infer dates/names, change the input file, access the internet, or output original cell values. Each report includes only cell positions, issue categories and a whole-file SHA-256 digest. These are potential review items, not guaranteed errors.

Supported: normal nonencrypted .xlsx up to 8 MiB, max 256 archive entries, 5000 rows, 25000 cells and 16 MiB uncompressed content. Rejects external relationships, macros, embedded files, bad ZIP paths/CRC, unsupported cell types and corrupt workbook structures. Some complex third-party XLSX formats are out of scope and fail closed.

## Offline verification

`python -B test_mira_xlsx_audit.py` runs 33 positive/negative tests, including the original and normalized workbooks inside `A40_FICTIONAL_FIRST25_XLSX_AUDIT_DEMO.zip`. That ZIP is self-created, fictional-only material from Mira Val PR #33, SHA-256 `840b04c6ba42e4ea40f298ca4bf0af8800ad4fe50c90bb06c99c5358173a5480`.

To inspect the included 25-row sample from the ZIP without modifying the original archive, extract `FICTIONAL_ORIGINAL_FIRST25.xlsx` into a temporary local folder and run the inspector on that file. No real buyer information or customer records are included.

## Delivery conditions

This is a no-upload, no-paid-API demonstration and **not** an XLSX cleanup service included in the published USD 29 CSV import rescue or invoice CSV validation starting from USD 49. Any real customer XLSX work requires a separately agreed scope, data-processing permission and a funded milestone. The user must verify permission to handle any third-party workbook before use.

Source: https://github.com/helgephoenix/mira-val-python-data-quality/pull/33

No client, order, delivery date, buyer acceptance or payment is claimed.
