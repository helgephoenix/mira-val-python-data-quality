"""Synthetic-only corpus generator acceptance tests."""
import tempfile
import unittest
from pathlib import Path
from generate_synthetic import build, make_message
from mail_sheet import convert


class GeneratorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.r = Path(self.tmp.name)
        self.inputs = self.r / "input"

    def test_generated_count(self):
        report = build(self.inputs, 12)
        self.assertEqual(report["count"], 12)
        self.assertEqual(len(list(self.inputs.glob("*.eml"))), 12)

    def test_fixed_example_domain(self):
        raw = make_message(2)
        self.assertIn(b"example.test", raw)

    def test_only_synthetic_contact_details(self):
        build(self.inputs, 15)
        for p in self.inputs.glob("*.eml"):
            self.assertIn(b"example.test", p.read_bytes())

    def test_47th_is_identical_bytes(self):
        report = build(self.inputs, 50)
        self.assertEqual(report["duplicate_fixtures"], 1)
        self.assertEqual(
            (self.inputs / "synthetic_00046.eml").read_bytes(),
            (self.inputs / "synthetic_00047.eml").read_bytes(),
        )

    def test_300_produces_six_exact_dupes(self):
        report = build(self.inputs, 300)
        self.assertEqual(report["duplicate_fixtures"], 6)
        audit = convert(self.inputs, self.r / "out.csv", self.r / "audit.json")
        self.assertEqual(audit["input_files"], 300)
        self.assertEqual(audit["rows_exported"], 294)
        self.assertEqual(audit["duplicates_skipped"], 6)
        self.assertEqual(audit["conflicting_message_ids"], 0)

    def test_rebuild_replaces_only_named_fixture(self):
        build(self.inputs, 12)
        special = self.inputs / "owner-not-synthetic.txt"
        special.write_text("keep", encoding="utf8")
        build(self.inputs, 5)
        self.assertEqual(special.read_text("utf8"), "keep")
        self.assertEqual(len(list(self.inputs.glob("*.eml"))), 5)

    def test_refuse_zero(self):
        with self.assertRaises(ValueError):
            build(self.inputs, 0)

    def test_refuse_large(self):
        with self.assertRaises(ValueError):
            build(self.inputs, 5001)


if __name__ == "__main__":
    unittest.main()
