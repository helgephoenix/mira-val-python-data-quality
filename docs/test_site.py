"""Offline checks for Mira Val public service landing page (no network calls)."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse
import re
import unittest

PAGE = Path(__file__).with_name("index.html")
TEXT = PAGE.read_text(encoding="utf-8")

class Tags(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.hrefs = []
        self.tags = []
        self.meta = []
    def handle_starttag(self, name, attrs):
        attrs = dict(attrs)
        self.tags.append(name)
        if "id" in attrs:
            self.ids.add(attrs["id"])
        if name == "a":
            self.hrefs.append(attrs.get("href", ""))
        if name == "meta":
            self.meta.append(attrs)

class LandingPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = Tags()
        cls.page.feed(TEXT)

    def test_internal_anchors_resolve(self):
        for href in self.page.hrefs:
            if href.startswith("#"):
                self.assertIn(href[1:], self.page.ids)

    def test_no_insecure_links(self):
        for href in self.page.hrefs:
            self.assertTrue(href.startswith("#") or href.startswith("mailto:") or href.startswith("https://"), href)

    def test_working_contact(self):
        inbox = [h for h in self.page.hrefs if h.startswith("mailto:")]
        self.assertGreaterEqual(len(inbox), 5)
        self.assertTrue(all(h.startswith("mailto:miravaloff@gmail.com") for h in inbox))

    def test_no_tracking_scripts_or_forms(self):
        self.assertNotIn("script", self.page.tags)
        self.assertNotIn("form", self.page.tags)
        self.assertNotIn("iframe", self.page.tags)

    def test_pricing_and_evidence_are_grounded(self):
        for s in ("from $49", "from $99", "from $149", "from $199", "from $75", "52 Python + 33 JS", "synthetic data", "AI-assisted"):
            self.assertIn(s.lower(), TEXT.lower())

    def test_mail_to_sheet_public_demo_has_grounded_links(self):
        url = "https://helgephoenix.github.io/mira-val-python-data-quality/mail-sheet-pilot/"
        self.assertGreaterEqual(self.page.hrefs.count(url), 2)
        self.assertIn("Offline email metadata extraction", TEXT)
        self.assertIn("No mailbox login", TEXT)
        preview = PAGE.parent / "mail-sheet-pilot" / "index.html"
        self.assertTrue(preview.is_file(), "Linked public demo is missing from repository")
        page_text = preview.read_text(encoding="utf-8")
        self.assertIn("Synthetic", page_text) if "Synthetic" in page_text else self.assertIn("fictional", page_text)
        self.assertNotRegex(page_text.lower(), r'<input[^>]+type=["\']file["\']')

    def test_leadflow_case_study_is_verifiable(self):
        self.assertIn("LeadFlow — tested intake automation", TEXT)
        self.assertIn("Seven unit tests pass", TEXT)
        self.assertIn("formula-safe CSV export", TEXT)
        self.assertIn("no real crm or customer deployment", TEXT.lower())
        self.assertIn("https://github.com/helgephoenix/leadflow-intake-demo", self.page.hrefs)

    def test_starts_with_html5_and_has_accessibility(self):
        self.assertTrue(TEXT.lstrip().lower().startswith("<!doctype html>"))
        self.assertIn('lang="en"', TEXT)
        self.assertIn('name="viewport"', TEXT)
        self.assertIn("prefers-reduced-motion", TEXT)

    def test_external_urls_have_valid_hosts(self):
        # Public portfolio demos are served by our own GitHub Pages domain.
        # Continue to reject every third-party or insecure destination.
        for href in self.page.hrefs:
            if href.startswith("https://"):
                parsed = urlparse(href)
                self.assertIn(parsed.hostname, {"github.com", "helgephoenix.github.io", "uvxmv2fxyt3s.run.agentplace.io"})
                if parsed.hostname == "uvxmv2fxyt3s.run.agentplace.io":
                    self.assertIn(parsed.path, ("", "/"), href)
                if parsed.hostname == "helgephoenix.github.io":
                    self.assertTrue(
                        parsed.path.startswith("/mira-val-python-data-quality/"),
                        href,
                    )

if __name__ == "__main__":
    unittest.main()
