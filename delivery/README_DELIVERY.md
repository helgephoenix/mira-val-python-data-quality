# Mira Val — Offline CSV Quality Kit v0.1.0

This portable MIT-licensed source-code package offers three independent Python tools to deliver a scoped data-cleaning milestone: (1) CSV contract validation; (2) conservative CSV deduplication; (3) email-based CRM contact consolidation with a separate manual review queue.

**Not an enterprise data processor, deployed client system, or evidence of previous paid contracts.** All included CSV inputs are fictional/synthetic. Test on copies and get explicit client authorization before using real files. Python 3.12+ and standard library only; no paid API, network or LLM dependency.

## Verify before execution

Extract the ZIP into a fresh directory. From the extracted kit's root:

```sh
python -B delivery/build_csv_kit.py --verify ../MiraVal-CSV-Quality-Kit-0.1.0.zip
```

Verification checks the explicit member allowlist, file type, timestamp, CRC and SHA-256 values, rejecting extra/duplicate/path-traversal entries.

## Run independent tests

```sh
python -B -m unittest discover -s csv_contract -p 'test_*.py' -v
python -B -m unittest discover -s csv_deduplication -p 'test_*.py' -v
python -B -m unittest discover -s crm_contacts -p 'test_*.py' -v
python -B -m unittest discover -s delivery -p 'test_*.py' -v
```

## Try the synthetic examples

```sh
python -B csv_deduplication/csv_dedupe.py csv_deduplication/synthetic_product_catalog.csv output_cleaned.csv
python -B crm_contacts/consolidate_contacts.py crm_contacts/source_A_synthetic.csv crm_contacts/source_B_synthetic.csv --out sample_review
```

The deduplication script writes a CSV and an accompanying JSON report, refusing overwrite by default. For the CRM sample, inspect contacts_master.csv, review_required.csv and audit.json. The required-column gate has separate instructions in csv_contract/README.md and csv_contract/INTEGRATION.md.

## Commercial delivery boundary

This is a tested starting point, not a promise that arbitrary data is safe or correct. Before a paid milestone, agree on input schema, sample fixtures, deduplication identity policy, retention/privacy, maximum file size, output format, manual-review policy, acceptance tests and handover. Some utilities buffer rows in memory and therefore require client-data size limits. Do not use GitHub Actions or public tickets with real customer files. Do not give clients unsupported claims about production history.

Published source and scoped service offers:
https://github.com/helgephoenix/mira-val-python-data-quality

## Rebuild deterministically from repository checkout

```sh
python -B delivery/build_csv_kit.py --out dist/MiraVal-CSV-Quality-Kit-0.1.0.zip
python -B delivery/build_csv_kit.py --verify dist/MiraVal-CSV-Quality-Kit-0.1.0.zip
```

The allowlist excludes .env, live customer records, local databases, caches and Git history. For identical source bytes, the ZIP and its manifest are identical across runs and machines.
