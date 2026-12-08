# S09 — 25 fictional invoice IDs: conservative casefold collision review

**Original reproducible limitation:** The published Mira Val [invoice reconciliation pilot](../README.md) version 0.1.0 detects exact repeated invoice IDs but treats `FICT-100` and `fict-100` as unrelated. Some downstream invoice importers use case-insensitive keys, so importing both could cause a collision. A **casefold match is not proof of duplicate invoices**: case-sensitive systems may legitimately distinguish them.

**One source-level improvement:** The existing `invoice_reconcile.py` now emits `invoice_id_casefold_collision_review` when a newly encountered, non-exact invoice ID matches an earlier identifier after Unicode `casefold()`. Existing `duplicate_invoice_id` remains unchanged. This adds an issue for human review; it does not change, delete, merge or case-normalize any invoice ID.

## First25 fully fictional Windows acceptance

| Result | Before: published source | After: S09 patched source |
| --- | ---: | ---: |
| Input logical CSV rows | 25 | 25 |
| Exact duplicate issues | 1 | 1 |
| New casefold-collision review issues | 0 | 3 |
| Total issues | 1 | 4 |
| Original file changed | No | No |

The before/after reports are `s09_baseline_issues.csv` and `s09_guarded_issues.csv`. The first source is preserved byte-for-byte as `baseline_invoice_reconcile.py` from published blob `2cc60ce96f43fd8e0d285547f315e8091bd9ac1c`. The improved source is verified against the pinned SHA256 in `s09_fixture.py`.

The 25-row original is `s09_original_25.csv`; `s09_original_byte_copy.csv` is a byte-identical copy. `s09_candidate_25.csv` is a **fictional demonstration candidate**, never authorized to import into a buyer system. `s09_row_decisions_25.csv` records every row's original and candidate SHA256, rule, state and issue counts without copying raw cell values. `s09_manifest_sha256.json` records all delivery file hashes and sizes.

## Explicit synthetic-only transformation approval

- **Permitted in this fixture only:** Remove leading/trailing ASCII spaces (`SP`) and tab characters (`TAB`) from `invoice_id` **only** when exactly one row exists in the entire casefold-normalized group, and the stripped ID remains within the fictional pattern `FICT-###` (case-insensitive). Six rows satisfy this rule.
- **HOLD, never normalize:** All eight rows belonging to any key group that collides after trim + Unicode casefold. These include three case-variant pairs and one existing exact-after-trim pair. Both sides of a collision stay byte-for-byte unchanged in the candidate.
- **Unchanged:** Eleven other rows. Other fields including dates, currencies and financial amounts are not transformed. Do not silently add an auto-merge rule, change case, round money, infer a currency or change a date.
- **Buyer approval is absent:** These rules are approved only for the fully invented fixture by the S09 test contract. A real buyer must explicitly approve any transformation separately before client data is handled.

## Run locally (Windows Python 3.12, stdlib only)

From the repository folder `invoice_reconciliation_pilot`:

```powershell
py -3.12 -B s09_casefold_first25/s09_fixture.py verify
py -3.12 -B -m unittest -v test_invoice_reconcile s09_casefold_first25.test_s09_fixture
```

For a new isolated checkout containing only the source and tests, `py -3.12 -B s09_casefold_first25/s09_fixture.py build` builds this exact fictional pack **only if none of its output files already exist**. The build will HOLD rather than overwrite existing evidence.

## Business boundaries

This is technical evidence for **one** separate scoped pilot. The published Mira Val offers remain **USD 29 fixed-scope CSV import rescue** or **invoice validation from USD 49**, with agreed written requirements. See [the clearly scoped UNSENT quote](UNSENT_29_49_SCOPE.md) and [the acceptance checklist](ACCEPTANCE_CHECKLIST.md).

**No actual customers, approved buyer transformations, order, funded milestone, buyer contact, sent email, paid API, financial assurance, or previous client work is claimed.** All IDs are `FICT-###` fictional tokens. The added warning is a possibility needing buyer-specific importer semantics and human judgment.
