"""Public metadata-only qualification for synthetic engineering pilots.

No network, file writes, credentials, payment, scheduling or customer-data access.
"""
from collections.abc import Mapping

TASKS = ("csv_audit", "crm_reconciliation", "webhook_qa")
FIELDS = frozenset({"task_type", "approximate_records", "data_is_synthetic",
                    "raw_personal_data", "contains_credentials",
                    "acceptance_criteria_defined"})


def _result(status, task=None, questions=(), message=""):
    return {"status": status, "task_type": task if task in TASKS else None,
            "questions": list(questions), "message": message,
            "human_approval_required": True, "no_customer_data_processed": True}


def qualify(request: Mapping) -> dict:
    """Fail closed on extra fields and secret/real-data flags; do not echo inputs."""
    if not isinstance(request, Mapping):
        return _result("invalid_metadata", message="Provide only metadata.")
    if set(request) - FIELDS:
        return _result("blocked_extra_fields", message="Only metadata fields; no raw data or secrets.")

    required_flags = ("data_is_synthetic", "raw_personal_data", "contains_credentials")
    if any(type(request.get(k)) is not bool for k in required_flags):
        return _result("invalid_metadata", message="Explicit sensitive-input flags required.")
    if request["raw_personal_data"] or request["contains_credentials"]:
        return _result("blocked_sensitive_input",
                       message="Do not submit real records or credentials. Use synthetic fixtures.")
    if not request["data_is_synthetic"]:
        return _result("needs_synthetic_sample",
                       message="Only synthetic examples may be provided.")

    task = request.get("task_type")
    if task not in TASKS:
        return _result("needs_task_type", questions=("Which of CSV, CRM or webhook QA?",))

    count = request.get("approximate_records")
    if count is not None and (type(count) is not int or not 0 <= count <= 10_000_000):
        return _result("invalid_metadata", task, message="Use integer count 0..10000000.")

    acceptance = request.get("acceptance_criteria_defined")
    if acceptance is not None and type(acceptance) is not bool:
        return _result("invalid_metadata", task, message="Acceptance flag must be boolean.")

    questions = []
    if count is None:
        questions.append("How many synthetic rows/events?")
    if not acceptance:
        questions.append("Which measurable acceptance criteria?")
    if task == "csv_audit":
        questions.append("Which required columns and duplicate rules?")
    elif task == "crm_reconciliation":
        questions.append("Which synthetic fields unambiguously identify matches?")
    else:
        questions.append("Which synthetic event IDs and retry rules?")
    return _result("human_review_required", task, questions[:3],
                   "Human must confirm scope, price, availability, and approved data handling.")
