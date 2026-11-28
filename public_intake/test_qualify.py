"""Standard-library regression suite for public intake."""
import unittest
from qualify import qualify


def request(**changes):
    data = {"task_type": "csv_audit", "approximate_records": 250,
            "data_is_synthetic": True, "raw_personal_data": False,
            "contains_credentials": False, "acceptance_criteria_defined": True}
    data.update(changes)
    return data


class IntakeTests(unittest.TestCase):
    def test_human_approval_always_required(self):
        self.assertEqual(qualify(request())["status"], "human_review_required")
        self.assertTrue(qualify(request())["human_approval_required"])

    def test_pii_rejected(self):
        self.assertEqual(qualify(request(raw_personal_data=True))["status"], "blocked_sensitive_input")

    def test_secret_rejected(self):
        self.assertEqual(qualify(request(contains_credentials=True))["status"], "blocked_sensitive_input")

    def test_non_synthetic_requires_fixture(self):
        self.assertEqual(qualify(request(data_is_synthetic=False))["status"], "needs_synthetic_sample")

    def test_unknown_field_blocked_without_echo(self):
        data = request(extra_secret="EXAMPLE_PRIVATE_KEY_12345")
        output = qualify(data)
        self.assertEqual(output["status"], "blocked_extra_fields")
        self.assertNotIn("EXAMPLE_PRIVATE_KEY_12345", repr(output))

    def test_invalid_task(self):
        self.assertEqual(qualify(request(task_type="send_emails"))["status"], "needs_task_type")

    def test_invalid_flag(self):
        self.assertEqual(qualify(request(raw_personal_data="false"))["status"], "invalid_metadata")

    def test_true_not_allowed_as_count(self):
        self.assertEqual(qualify(request(approximate_records=True))["status"], "invalid_metadata")

    def test_out_of_range_count(self):
        for n in (-1, 10_000_001, 2.5):
            with self.subTest(n=n):
                self.assertEqual(qualify(request(approximate_records=n))["status"], "invalid_metadata")

    def test_questions_for_missing_details(self):
        x = qualify(request(approximate_records=None, acceptance_criteria_defined=False))
        self.assertGreaterEqual(len(x["questions"]), 2)

    def test_crm_unambiguous(self):
        self.assertTrue(any("unambiguously" in x for x in
                            qualify(request(task_type="crm_reconciliation"))["questions"]))

    def test_webhook_retry(self):
        self.assertTrue(any("retry" in x for x in
                            qualify(request(task_type="webhook_qa"))["questions"]))

    def test_non_mapping_rejected(self):
        self.assertEqual(qualify("password")["status"], "invalid_metadata")

    def test_never_return_unsafe_success(self):
        self.assertNotIn(qualify(request())["status"], ("booked", "paid", "deployed"))


if __name__ == "__main__":
    unittest.main()
