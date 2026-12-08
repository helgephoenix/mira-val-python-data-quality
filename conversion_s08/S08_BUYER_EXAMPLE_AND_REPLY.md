# Mira Val — public fictional invoice example and reply template

**Status:** source-linked portfolio illustration and UNSENT response template. No client, booking, submitted proposal, funded milestone, completed commercial order, or email-delivery verification is implied.

## Four-row published example — entirely fictional

Mira Val's [invoice CSV reconciliation demo](../invoice_reconciliation_pilot/README.md) includes [four fictional rows](../invoice_reconciliation_pilot/fictional_invoices.csv), with six required CSV headers:

`invoice_id,invoice_date,currency,subtotal,tax,total`

For the published fixture, the [offline invoice validator](../invoice_reconciliation_pilot/invoice_reconcile.py) detects exactly **three** review issues across the four rows:

| CSV row | Issue code | Explanation |
|---|---|---|
| 4 | `duplicate_invoice_id` | This fictional ID was already used on CSV row 3. |
| 4 | `subtotal_tax_total_mismatch` | The fictional subtotal plus tax does not equal the reported total. |
| 5 | `invalid_invoice_date` | The fictional date is not a valid calendar date. |

No original row is corrected or discarded. The report shows only row numbers and issue codes, not invoice cell values. This sample demonstrates an independently reproducible validation check, **not** a completed buyer delivery or tax/accounting certification.

The published offer for such a limited invoice CSV validation pilot starts **from USD 49**, with final scope and price agreed in writing. The separate **USD 29** entry pilot covers a single authorized CSV import error or up to two agreed cleanup/validation rules (within its published row/column limits). No paid onboarding, account creation or client-file upload is required just to request a private quote.

## Reusable private quote reply — template, NOT SENT

**Subject:** Mira Val — CSV / invoice pilot scope and acceptance

Thanks for your enquiry about a small CSV or invoice-validation task.

To determine whether the published scope fits, please share *only non-confidential metadata*: the name of the importer or spreadsheet software, approximate number of rows and columns, fictional header names, the expected result, the desired deadline and your acceptance criteria. A wholly invented 3–5-row example is enough for an initial discussion.

For CSV import rescue, the published starting pilot is USD 29 for one authorized CSV within 500 rows and 20 columns, to diagnose one format issue or apply up to two agreed rules. For invoice CSV validation, the indicative offer is **from USD 49** for one authorized export within 500 rows, 20 columns and 1 MB. Final price and availability are confirmed in writing; this message is not an accepted order or payment request.

Please do not email real invoices, client contact lists, credentials, bank details, private source files or API tokens before we agree on secure handling and a protected payment arrangement. If the task fits, we can confirm the exact rule list, deliverables, deadline, one included recheck or revision as applicable, and measurable acceptance criteria.

Portfolio: https://github.com/helgephoenix/mira-val-python-data-quality

**Action:** UNSENT template; no recipient selected. The public GitHub [pilot enquiry form](https://github.com/helgephoenix/mira-val-python-data-quality/issues/new?template=paid_pilot_enquiry.yml) requires sign-in and must contain only non-confidential metadata. For private first contact without a GitHub login, email [miravaloff@gmail.com](mailto:miravaloff@gmail.com?subject=Mira%20Val%20small%20pilot%20quote); this link opens an email draft locally and does not send automatically.
