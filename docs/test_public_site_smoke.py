"""Offline, network-free tests for the public-site monitor."""
import io
import unittest
from unittest.mock import patch
from urllib.error import URLError

import public_site_smoke as smoke


class Response:
    status = 200
    def __init__(self, body, url=smoke.BASE + "/", ctype="text/html"):
        self.payload = body
        self.url = url
        self.headers = self
        self.ctype = ctype
    def get_content_type(self):
        return self.ctype
    def geturl(self):
        return self.url
    def read(self, count):
        return self.payload[:count]
    def __enter__(self):
        return self
    def __exit__(self, *unused):
        return False


class SiteTests(unittest.TestCase):
    def test_allowlist_exact_domain(self):
        self.assertTrue(smoke.allowed(smoke.BASE + "/"))
        self.assertFalse(smoke.allowed("https://evil.example/mira-val-python-data-quality/"))
        self.assertFalse(smoke.allowed("http://helgephoenix.github.io/mira-val-python-data-quality/"))
        self.assertFalse(smoke.allowed("https://helgephoenix.github.io.evil.example/mira-val-python-data-quality/"))
    def test_reject_credentials_or_query(self):
        self.assertFalse(smoke.allowed(smoke.BASE + "/?token=abc"))
        self.assertFalse(smoke.allowed("https://guest:pass@helgephoenix.github.io/mira-val-python-data-quality/"))
    def test_reject_out_of_scope_path(self):
        with self.assertRaises(ValueError):
            smoke.inspect("/admin", opener=lambda *a, **k: None)
    def test_good_home(self):
        content=b"<html> LeadFlow miravaloff@gmail.com"
        row=smoke.inspect("/", opener=lambda req, timeout: Response(content))
        self.assertEqual((row["status"], row["markers"]), (200, 3))
    def test_reject_missing_evidence(self):
        with self.assertRaises(ValueError):
            smoke.inspect("/", opener=lambda req, timeout: Response(b"<html> No proof"))
    def test_reject_external_redirect(self):
        with self.assertRaises(ValueError):
            smoke.inspect("/", opener=lambda req, timeout: Response(b"", "https://evil.example/"))
    def test_reject_binary_response(self):
        with self.assertRaises(ValueError):
            smoke.inspect("/", opener=lambda req, timeout: Response(b"", ctype="application/octet-stream"))
    def test_reject_size_cap(self):
        with self.assertRaises(ValueError):
            smoke.inspect("/", opener=lambda req, timeout: Response(b"X" * (smoke.MAX_HTML_BYTES+100)))
    def test_fail_closed_with_retries(self):
        calls=[]
        def fail(path):
            calls.append(path)
            raise URLError("unavailable")
        report=smoke.check_all(inspector=fail, retries=1, sleeper=lambda s: None)
        self.assertEqual(report["status"], "HOLD_PUBLIC_PAGE_FAILURE")
        self.assertEqual(len(calls), 2*len(smoke.EXPECT))
        self.assertEqual(report["passed"], 0)
    def test_success_report_four_pages(self):
        def fake(path):
            return {"path": path, "status": 200}
        report=smoke.check_all(inspector=fake, retries=0, sleeper=lambda s: None)
        self.assertEqual((report["passed"],report["total"]), (4,4))
        self.assertEqual(report["status"], "PASS_ALL_PUBLIC_PAGES")
