"""Read-only public Mira Val website health check for GitHub Actions.

No credentials, tracking, form posts, browser automation or paid services.
Only fetches explicitly allowlisted public GitHub Pages URLs.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime, timezone
from urllib import error, parse, request

BASE = "https://helgephoenix.github.io/mira-val-python-data-quality"
EXPECT = {
    "/": ("<html", "LeadFlow", "miravaloff@gmail.com"),
    "/mail-sheet-pilot/": ("<html", "Mail-to-Sheet Pilot", "Mira Val"),
    "/n8n-contact-intake-demo/": ("<html", "n8n Contact Intake", "miravaloff@gmail.com"),
    "/intake/": ("<html", "Plan a small QA pilot", "Mira Val"),
}
MAX_HTML_BYTES = 512_000
TIMEOUT_SECONDS = 12


def allowed(url: str) -> bool:
    parts = parse.urlsplit(url)
    return (parts.scheme == "https"
            and parts.hostname == "helgephoenix.github.io"
            and parts.username is None
            and parts.password is None
            and parts.port is None
            and not parts.query
            and not parts.fragment
            and parts.path.startswith("/mira-val-python-data-quality/"))


def inspect(path: str, *, opener=request.urlopen) -> dict:
    if path not in EXPECT:
        raise ValueError("not an allowlisted demo path")
    url = BASE + path
    if not allowed(url):
        raise ValueError("invalid public URL")
    req = request.Request(url, headers={"User-Agent": "MiraVal-Public-Site-Smoke/1.0"})
    with opener(req, timeout=TIMEOUT_SECONDS) as response:
        if not allowed(response.geturl()):
            raise ValueError("unexpected redirect destination")
        if response.status != 200:
            raise RuntimeError("HTTP status " + str(response.status))
        if response.headers.get_content_type() != "text/html":
            raise ValueError("unexpected content type")
        raw = response.read(MAX_HTML_BYTES + 1)
        if len(raw) > MAX_HTML_BYTES:
            raise ValueError("HTML size over cap")
        body = raw.decode("utf-8")
        missing = [x for x in EXPECT[path] if x.lower() not in body.lower()]
        if missing:
            raise ValueError("missing required public markers: " + ", ".join(missing))
        return {"path": path, "status": 200, "bytes": len(raw), "markers": len(EXPECT[path])}


def check_all(*, inspector=inspect, retries: int = 2, sleeper=time.sleep) -> dict:
    result = {"schema": "mira.public.websites.smoke.v1",
              "utc": datetime.now(timezone.utc).isoformat(),
              "checks": [], "noSensitiveInputs": True,
              "networkRequests": "GET / public allowlist only"}
    for path in EXPECT:
        row = None
        for attempt in range(retries + 1):
            try:
                row = inspector(path)
                break
            except (OSError, ValueError, RuntimeError, UnicodeError, error.URLError) as exc:
                # Do not print exception URLs, response bodies, or potential credentials.
                row = {"path": path, "errorType": type(exc).__name__, "pass": False}
                if attempt < retries:
                    sleeper(min(2 ** attempt, 4))
        row["pass"] = row.get("status") == 200
        result["checks"].append(row)
    result["passed"] = sum(bool(r["pass"]) for r in result["checks"])
    result["total"] = len(EXPECT)
    result["status"] = "PASS_ALL_PUBLIC_PAGES" if result["passed"] == result["total"] else "HOLD_PUBLIC_PAGE_FAILURE"
    return result


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--no-retries", action="store_true")
    args = p.parse_args()
    report = check_all(retries=0 if args.no_retries else 2)
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] == report["total"] else 1


if __name__ == "__main__":
    sys.exit(main())
