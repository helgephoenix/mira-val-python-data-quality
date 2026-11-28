# Public Intake Contract v0.1

Small, **offline** Python 3.12+ reference for qualifying synthetic-only CSV,
CRM and webhook QA pilot requests. No dependencies, network requests,
persistence, payment, meetings, credential storage or customer-data processing.

Run: `cd public_intake && python -m unittest -v test_qualify`

Use:

```python
from qualify import qualify
result = qualify({
    "task_type": "webhook_qa",
    "approximate_records": 500,
    "data_is_synthetic": True,
    "raw_personal_data": False,
    "contains_credentials": False,
    "acceptance_criteria_defined": False,
})
assert result["status"] == "human_review_required"
```

Accepted metadata: `task_type` (csv_audit, crm_reconciliation, webhook_qa),
`approximate_records` (optional 0..10000000), `data_is_synthetic`,
`raw_personal_data`, `contains_credentials` (all required booleans), and
`acceptance_criteria_defined` (optional boolean).

Unknown keys, sensitive-input flags and real samples cause a hold. Input
values are not echoed. Always requires a human to approve scope, data,
price and availability; it never books, charges or deploys.

**Limit:** This is a metadata gate, **not** a DLP detector or certified
privacy control. The calling application must enforce this schema before
accepting content and must avoid logging raw submissions.

Public demonstrator only. It has no access or authorization to private
agents, private conversations, personal files, internal memories or live
customer systems. No privileged service is embedded in this repository.

Contributions and issues should use entirely synthetic examples. Never
submit real personal records, passwords, private URLs or API credentials.
