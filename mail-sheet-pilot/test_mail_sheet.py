"""Behavior, safety and CLI tests for offline email-to-sheet pilot."""
import csv
import io
import json
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from datetime import timezone
from email.message import EmailMessage
from pathlib import Path
from unittest.mock import patch

from mail_sheet import (
    VisibleHTML, classify, safe_cell, redact, parse_record, convert,
    HEADERS, extract_text, main,
)

SECRET = b"synthetic-test-key-only-0123456789"


def fixture(subject="Hello", body="This is a test", sender="alpha@example.test",
            mid="<a@example.test>", date="Sun, 29 Nov 2026 10:00:00 +0000",
            html=False, attached=False):
    m = EmailMessage()
    if sender is not None:
        m["From"] = sender
    m["To"] = "demo@example.test"
    if subject is not None:
        m["Subject"] = subject
    if date is not None:
        m["Date"] = date
    if mid is not None:
        m["Message-ID"] = mid
    if html:
        m.set_content("<html><body><p>HTML marker</p><script>bad()</script></body></html>", subtype="html")
    else:
        m.set_content(body)
    if attached:
        m.add_attachment(b"fake", maintype="application", subtype="octet-stream", filename="demo.txt")
    return m.as_bytes()


class ParsedTests(unittest.TestCase):
    def test_standard_record(self):
        row, identity, flags = parse_record(fixture(), SECRET)
        self.assertEqual(row["category"], "general")
        self.assertEqual(row["received_utc"], "2026-11-29T10:00:00Z")
        self.assertEqual(identity, "id:<a@example.test>")
        self.assertEqual(flags, [])

    def test_default_hides_text(self):
        row, _, _ = parse_record(fixture(subject="Secret =SUM(A:A)"), SECRET)
        self.assertEqual(row["subject"], "[OMITTED]")
        self.assertEqual(row["excerpt"], "[OMITTED]")

    def test_sender_not_raw(self):
        row, _, _ = parse_record(fixture(), SECRET)
        self.assertNotIn("@", row["sender_ref"])
        self.assertEqual(len(row["sender_ref"]), 16)

    def test_sender_ref_reproducible(self):
        r1, _, _ = parse_record(fixture(), SECRET)
        r2, _, _ = parse_record(fixture(), SECRET)
        self.assertEqual(r1["sender_ref"], r2["sender_ref"])

    def test_secret_changes_token(self):
        r1, _, _ = parse_record(fixture(), SECRET)
        r2, _, _ = parse_record(fixture(), b"other-synthetic-key-0123456789")
        self.assertNotEqual(r1["sender_ref"], r2["sender_ref"])

    def test_classify_billing(self):
        self.assertEqual(classify("Refund request", "hello")[0], "billing")

    def test_classify_support(self):
        self.assertEqual(classify("Error on login", "failed again")[0], "support")

    def test_classify_sales(self):
        self.assertEqual(classify("pricing proposal", "please quote")[0], "sales")

    def test_priority_urgent(self):
        self.assertEqual(classify("URGENT billing", "")[1], "high")

    def test_priority_normal(self):
        self.assertEqual(classify("hello", "")[1], "normal")

    def test_ukrainian(self):
        self.assertEqual(classify("Питання", "терміново оплату")[1], "high")

    def test_german(self):
        self.assertEqual(classify("Rechnung", "Bitte prüfen")[0], "billing")

    def test_invalid_date_review(self):
        row, _, flags = parse_record(fixture(date=None), SECRET)
        self.assertEqual(row["received_utc"], "")
        self.assertIn("REVIEW_DATE", flags)

    def test_timezone_normalized(self):
        row, _, _ = parse_record(fixture(date="Sun, 29 Nov 2026 13:00:00 +0300"), SECRET)
        self.assertEqual(row["received_utc"], "2026-11-29T10:00:00Z")

    def test_missing_sender_review(self):
        row, _, flags = parse_record(fixture(sender=None), SECRET)
        self.assertEqual(row["sender_ref"], "")
        self.assertIn("REVIEW_SENDER", flags)

    def test_attachment_flagged_not_read(self):
        row, _, flags = parse_record(fixture(attached=True), SECRET)
        self.assertEqual(row["has_attachment"], "yes")
        self.assertIn("ATTACHMENT_NOT_PROCESSED", flags)

    def test_html_fallback(self):
        row, _, flags = parse_record(fixture(html=True, body=""), SECRET, True)
        self.assertIn("HTML marker", row["excerpt"])
        self.assertNotIn("bad()", row["excerpt"])

    def test_html_parser_nested(self):
        p = VisibleHTML()
        p.feed("<style>secret</style><div>safe <b>content</b></div><script>secret</script>")
        self.assertEqual(p.text(), "safe content")

    def test_cell_formula_equals(self):
        self.assertEqual(safe_cell("=2+5"), "'=2+5")

    def test_cell_formula_plus(self):
        self.assertEqual(safe_cell("+SUM(1,1)"), "'+SUM(1,1)")

    def test_cell_formula_minus(self):
        self.assertEqual(safe_cell("-1+1"), "'-1+1")

    def test_cell_formula_at(self):
        self.assertEqual(safe_cell("@SUM(A:A)"), "'@SUM(A:A)")

    def test_cell_controls_no_newline(self):
        self.assertEqual(safe_cell("a\nb\r\x00c"), "a b c")

    def test_redacts_common_contact(self):
        s = redact("Email x@example.org; call +1 (555) 010-1234")
        self.assertNotIn("x@example.org", s)
        self.assertIn("[EMAIL]", s)
        self.assertIn("[PHONE]", s)

    def test_optional_excerpt_redacted(self):
        row, _, _ = parse_record(fixture(subject="Email me a@e.com", body="Call +1 555 010 1234"), SECRET, True)
        self.assertNotIn("a@e.com", row["subject"])
        self.assertNotIn("555", row["excerpt"])

    def test_headers_are_stable(self):
        self.assertEqual(len(HEADERS), 10)


class ConversionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.inbox = self.base / "input"
        self.inbox.mkdir()
        self.out = self.base / "table.csv"
        self.audit = self.base / "audit.json"

    def put(self, i, **kwargs):
        (self.inbox / f"demo_{i:04d}.eml").write_bytes(fixture(**kwargs))

    def run_export(self, **kwargs):
        return convert(self.inbox, self.out, self.audit, secret=SECRET, **kwargs)

    def rows(self):
        with self.out.open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    def test_empty_folder_has_header(self):
        a = self.run_export()
        self.assertEqual(a["rows_exported"], 0)
        self.assertEqual(self.rows(), [])

    def test_two_messages_export(self):
        self.put(1, mid="<a@e.test>")
        self.put(2, mid="<b@e.test>", subject="Urgent invoice")
        a = self.run_export()
        self.assertEqual(a["rows_exported"], 2)
        self.assertEqual(self.rows()[1]["category"], "billing")
        self.assertEqual(self.rows()[1]["priority"], "high")

    def test_duplicate_message_id(self):
        self.put(1, mid="<same@e.test>")
        self.put(2, mid="<same@e.test>")
        a = self.run_export()
        self.assertEqual(a["rows_exported"], 1)
        self.assertEqual(a["duplicates_skipped"], 1)
        self.assertEqual(a["conflicting_message_ids"], 0)

    def test_duplicate_id_conflicting_payload(self):
        self.put(1, mid="<same@e.test>", body="A")
        self.put(2, mid="<same@e.test>", body="B")
        a = self.run_export()
        self.assertEqual(a["rows_exported"], 1)
        self.assertEqual(a["conflicting_message_ids"], 1)

    def test_no_message_id_content_hash(self):
        self.put(1, mid=None)
        self.put(2, mid=None)
        a = self.run_export()
        self.assertEqual(a["rows_exported"], 1)

    def test_valid_utf8_with_bom(self):
        self.put(1)
        self.run_export()
        self.assertTrue(self.out.read_bytes().startswith(b"\xef\xbb\xbf"))

    def test_audit_has_no_raw_address(self):
        self.put(1)
        self.run_export()
        text = self.audit.read_text("utf-8-sig")
        self.assertNotIn("alpha@example.test", text)
        self.assertNotIn("This is a test", text)

    def test_max_bytes_rejects_before_export(self):
        self.put(1)
        with self.assertRaises(ValueError):
            self.run_export(max_bytes=10)
        self.assertFalse(self.out.exists())

    def test_count_limit_rejects_before_export(self):
        self.put(1)
        self.put(2, mid="<other@e.test>")
        with self.assertRaises(ValueError):
            self.run_export(limit=1)
        self.assertFalse(self.out.exists())

    def test_same_output_collision(self):
        self.put(1)
        with self.assertRaises(ValueError):
            convert(self.inbox, self.out, self.out, secret=SECRET)

    def test_short_secret_rejected(self):
        self.put(1)
        with self.assertRaises(ValueError):
            convert(self.inbox, self.out, self.audit, secret=b"too-short")

    def test_omits_subject_and_excerpt(self):
        self.put(1)
        self.run_export()
        row = self.rows()[0]
        self.assertEqual(row["subject"], "[OMITTED]")
        self.assertEqual(row["excerpt"], "[OMITTED]")

    def test_deterministic_keys_with_secret(self):
        self.put(1)
        self.run_export()
        before = self.rows()
        self.run_export()
        self.assertEqual(before, self.rows())

    def test_audit_counts_attachments(self):
        self.put(1, attached=True)
        a = self.run_export()
        self.assertEqual(a["review_counts"]["ATTACHMENT_NOT_PROCESSED"], 1)

    def test_includes_text_when_opt_in(self):
        self.put(1, subject="=2+5")
        self.run_export(include_text=True)
        self.assertEqual(self.rows()[0]["subject"], "'=2+5")

    def test_cli_requires_ack(self):
        with self.assertRaises(SystemExit) as cm:
            main([str(self.inbox), "--csv", str(self.out), "--audit", str(self.audit), "--include-text"])
        self.assertEqual(cm.exception.code, 2)
        self.assertFalse(self.out.exists())

    def test_no_secret_means_nonrepeatable_reference(self):
        self.put(1)
        a = convert(self.inbox, self.out, self.audit)
        before = self.rows()[0]["sender_ref"]
        b = convert(self.inbox, self.out, self.audit)
        after = self.rows()[0]["sender_ref"]
        self.assertNotEqual(before, after)
        self.assertFalse(a["sender_refs_stable_between_runs"])
        self.assertFalse(b["sender_refs_stable_between_runs"])

    def test_ineligible_symlink_folder(self):
        if not hasattr(Path, "symlink_to"):
            self.skipTest("no symlink support")
        alias = self.base / "alias"
        try:
            alias.symlink_to(self.inbox, target_is_directory=True)
        except OSError:
            self.skipTest("symlink privileges not available on Windows")
        with self.assertRaises(ValueError):
            convert(alias, self.out, self.audit, secret=SECRET)


if __name__ == "__main__":
    unittest.main()
