"""C07: offline deterministic HTTP failure/recovery rehearsal, Python 3.12 stdlib.

Strictly synthetic JSONL script. No sockets, urllib, subprocess, DNS, HTTP requests,
sleep, environment access, production changes, paid services or client data.
The instrumented transport is an in-memory deterministic stub, never a network client.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path

SCHEMA = "mira.c07.offline_http_replay.v1"
CASES = {"demo-orders": "/demo/orders/health",
         "demo-inventory": "/demo/inventory/health"}
KNOWN_STATUS = {200, 400, 401, 403, 404, 429, 500, 502, 503, 504}
KNOWN_BODY_TAG = {"synthetic_unavailable", "synthetic_ready",
                  "synthetic_unauthorized", "synthetic_timeout", "synthetic_rate_limit",
                  "synthetic_error"}
REQUEST_HEADERS = {"Accept": "application/json",
                   "Authorization": "SYNTHETIC-DEMO-NOT-CREDENTIAL",
                   "X-Test-Trace": "demo-trace-only"}
RESPONSE_HEADERS = {"Content-Type": "application/json",
                    "Retry-After": "1",
                    "WWW-Authenticate": "Synthetic"}
RETRYABLE = {500, 502, 503, 504}
TAG_BY_HTTP_STATUS = {200:"synthetic_ready",401:"synthetic_unauthorized",
                      403:"synthetic_unauthorized",429:"synthetic_rate_limit",
                      503:"synthetic_unavailable"}
SENSITIVE_MARKERS = ("Authorization", "X-Test-Trace", "WWW-Authenticate")

class ScopeHold(ValueError):
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason

def sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()

def exact(obj, expected: set[str], reason: str) -> None:
    if type(obj) is not dict or set(obj) != expected:
        raise ScopeHold(reason)

def no_duplicate_keys(pairs):
    keys = [key for key, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ScopeHold("DUPLICATE_JSON_KEYS")
    return dict(pairs)

def parse_fixture(raw: bytes) -> list[dict]:
    if len(raw) > 8192:
        raise ScopeHold("MAX_8192_BYTES")
    if b"\x00" in raw:
        raise ScopeHold("BINARY_INPUT")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeError:
        raise ScopeHold("EXPECTED_UTF8") from None
    lines = text.splitlines()
    if len(lines) != 2 or any(not x or len(x) > 4096 for x in lines):
        raise ScopeHold("EXACT_TWO_JSONL_RECORDS")
    results = []
    for line in lines:
        try:
            item = json.loads(line, object_pairs_hook=no_duplicate_keys,
                              parse_constant=lambda x: (_ for _ in ()).throw(ScopeHold("INVALID_JSON_CONSTANT")))
        except (json.JSONDecodeError, UnicodeError):
            raise ScopeHold("INVALID_JSONL") from None
        exact(item, {"case_id", "method", "path", "headers", "timeout_ms", "steps"},
              "UNKNOWN_CASE_KEYS")
        case = item["case_id"]
        if type(case) is not str or case not in CASES:
            raise ScopeHold("UNKNOWN_FICTIONAL_CASE")
        if item["method"] != "GET" or item["path"] != CASES[case]:
            raise ScopeHold("UNAPPROVED_TEST_ONLY_ROUTE")
        if type(item["timeout_ms"]) is not int or not (100 <= item["timeout_ms"] <= 750):
            raise ScopeHold("TIMEOUT_OUT_OF_BOUNDS")
        if type(item["headers"]) is not dict or not item["headers"]:
            raise ScopeHold("INVALID_REQUEST_HEADERS")
        if any(name not in REQUEST_HEADERS or REQUEST_HEADERS[name] != value
               for name, value in item["headers"].items()):
            raise ScopeHold("UNAPPROVED_REQUEST_HEADERS")
        steps = item["steps"]
        if type(steps) is not list or not (1 <= len(steps) <= 2):
            raise ScopeHold("ONE_OR_TWO_SCRIPTED_STEPS_REQUIRED")
        for step in steps:
            exact(step, {"kind", "status", "elapsed_ms", "headers", "body_tag"},
                  "UNKNOWN_STEP_KEYS")
            kind = step["kind"]
            if kind not in ("response", "timeout"):
                raise ScopeHold("UNKNOWN_STEP_KIND")
            if type(step["elapsed_ms"]) is not int or step["elapsed_ms"] < 0:
                raise ScopeHold("INVALID_ELAPSED_MS")
            if kind == "timeout":
                if step["status"] is not None or step["headers"] != {} or \
                   step["body_tag"] != "synthetic_timeout" or \
                   step["elapsed_ms"] != item["timeout_ms"]:
                    raise ScopeHold("INVALID_TIMEOUT_STUB")
            else:
                if type(step["status"]) is not int or step["status"] not in KNOWN_STATUS:
                    raise ScopeHold("UNKNOWN_HTTP_STATUS")
                if step["elapsed_ms"] > item["timeout_ms"]:
                    raise ScopeHold("SIMULATED_TIMEOUT_BUDGET_EXCEEDED")
                if type(step["headers"]) is not dict or any(
                    name not in RESPONSE_HEADERS or RESPONSE_HEADERS[name] != value
                    for name, value in step["headers"].items()
                ):
                    raise ScopeHold("UNAPPROVED_RESPONSE_HEADERS")
                if type(step["body_tag"]) is not str or step["body_tag"] not in KNOWN_BODY_TAG:
                    raise ScopeHold("UNAPPROVED_BODY_TAG")
                if step["body_tag"] != TAG_BY_HTTP_STATUS.get(step["status"], "synthetic_error"):
                    raise ScopeHold("INCONSISTENT_STATUS_BODY_TAG")
        first = steps[0]
        if first["kind"] == "response" and first["status"] == 200:
            raise ScopeHold("INITIAL_FAILURE_REQUIRED")
        if len(steps) > 1 and first["kind"] == "response" and first["status"] not in RETRYABLE:
            raise ScopeHold("UNSAFE_SECOND_ATTEMPT")
        if len(steps) > 1 and steps[0]["kind"] == "timeout":
            pass
        results.append(item)
    if {r["case_id"] for r in results} != set(CASES):
        raise ScopeHold("REQUIRE_TWO_DISTINCT_FICTIONAL_CASES")
    return sorted(results, key=lambda x: x["case_id"])

def redacted_headers(headers: dict) -> dict:
    """Never expose header values. Preserve only names to prove masking."""
    return {name: "[REDACTED]" for name in sorted(headers)}

class StubTimeout(Exception):
    pass

class DeterministicTransport:
    """Pure in-memory response/timeout queue; absolutely no network backend."""
    def __init__(self, steps: list[dict]):
        self.steps = steps
        self.calls = 0

    def request(self, method: str, path: str, headers: dict, timeout_ms: int):
        if self.calls >= len(self.steps):
            raise ScopeHold("STUB_QUEUE_EXHAUSTED")
        if method != "GET" or not path.startswith("/demo/") or \
           type(timeout_ms) is not int or not (100 <= timeout_ms <= 750):
            raise ScopeHold("DISALLOWED_STUB_REQUEST")
        self.calls += 1
        scripted = self.steps[self.calls - 1]
        if scripted["kind"] == "timeout":
            raise StubTimeout()
        return scripted

SAFE_NEXT = {
    "SIMULATED_RECOVERY_AFTER_RETRY": "Reproduce with buyer-approved test-only evidence; no real uptime claim.",
    "AUTH_HOLD_NO_RETRY": "Review authorized token scope offline; never copy credentials into reports.",
    "RATE_LIMIT_HOLD_NO_RETRY": "Inspect documented test quota and retry policy; no automatic extra calls.",
    "TIMEOUT_HOLD": "Check approved test timeout and local request path without network probing.",
    "SERVER_FAILURE_HOLD": "Review sanitized test-only error metadata and upstream dependencies.",
    "CLIENT_ERROR_HOLD": "Check test request contract and permissions; do not modify services.",
}

def classify(item: dict):
    transport = DeterministicTransport(item["steps"])
    events = []
    outcome = None
    for attempt in range(1, 3):
        try:
            response = transport.request(item["method"], item["path"],
                                         item["headers"], item["timeout_ms"])
            status = response["status"]
            status_tag = "HTTP_" + str(status)
            elapsed = response["elapsed_ms"]
            response_headers = redacted_headers(response["headers"])
        except StubTimeout:
            status = None
            status_tag = "SIMULATED_TIMEOUT"
            elapsed = item["timeout_ms"]
            response_headers = {}
        # No request or response body, headers, token, endpoint hostname or URL is emitted.
        retry = (status is None or status in RETRYABLE) and \
                attempt == 1 and len(item["steps"]) >= 2
        events.append({
            "case_id": item["case_id"], "attempt": attempt,
            "method": "GET", "route": item["path"],
            "request_headers": redacted_headers(item["headers"]),
            "response_headers": response_headers,
            "timeout_ms": item["timeout_ms"], "elapsed_ms": elapsed,
            "observed_stub": status_tag,
            "decision": "SIMULATED_RETRY_ONCE" if retry else "STOP",
            "made_network_request": False,
        })
        if status == 200 and attempt > 1:
            outcome = "SIMULATED_RECOVERY_AFTER_RETRY"
        elif status in (401, 403):
            outcome = "AUTH_HOLD_NO_RETRY"
        elif status == 429:
            outcome = "RATE_LIMIT_HOLD_NO_RETRY"
        elif status in RETRYABLE:
            outcome = "SERVER_FAILURE_HOLD"
        elif status is None:
            outcome = "TIMEOUT_HOLD"
        elif status is not None:
            outcome = "CLIENT_ERROR_HOLD"
        if not retry:
            break
    if outcome is None:
        raise ScopeHold("NO_CLASSIFICATION")
    return {
        "case_id": item["case_id"], "classification": outcome,
        "attempts": transport.calls,
        "safe_next_step": SAFE_NEXT[outcome],
        "real_request_count": 0, "root_cause_confirmed": False,
        "real_recovery_confirmed": False,
    }, events

def analyze(raw: bytes):
    items = parse_fixture(raw)
    reports, events = [], []
    for item in items:
        summary, trace = classify(item)
        reports.append(summary)
        events.extend(trace)
    # Both files are fully deterministic, with no clock, randomness, network state.
    event_bytes = ("\n".join(json.dumps(x, sort_keys=True, separators=(",", ":"))
                             for x in events) + "\n").encode("utf-8")
    summary = {
        "schema": SCHEMA, "status": "SYNTHETIC_TRIAGE_COMPLETE",
        "two_distinct_test_only_cases": len(reports) == 2,
        "cases": reports, "events": len(events),
        "replay_sha256": sha(raw), "attempts_jsonl_sha256": sha(event_bytes),
        "max_simulated_attempts_per_case": 2,
        "max_timeout_ms": 750,
        "actual_network_requests": 0, "customer_data_used": False,
        "customer_api_recovery_verified": False, "funding_verified": False,
        "buyer_contacted": False, "work_may_start": False,
        "note": "All results are offline fictional response stubs, NOT a live buyer API diagnosis."
    }
    return event_bytes, summary

def atomic_write(path: Path, data: bytes):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp = tempfile.mkstemp(prefix=".c07-", dir=path.parent)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)

def run(source: Path, output: Path):
    if source.is_symlink() or not source.is_file() or source.suffix.lower() != ".jsonl":
        raise ScopeHold("REGULAR_SYNTHETIC_JSONL_REQUIRED")
    if output.is_symlink() or (output.exists() and not output.is_dir()):
        raise ScopeHold("UNSAFE_OUTPUT_DIRECTORY")
    if any((output / name).resolve() == source.resolve()
           for name in ("attempts.jsonl", "summary.json")):
        raise ScopeHold("INPUT_OUTPUT_COLLISION")
    raw = source.read_bytes()
    events, result = analyze(raw)
    atomic_write(output / "attempts.jsonl", events)
    atomic_write(output / "summary.json",
                 (json.dumps(result, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    return result

def cli(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Offline deterministic synthetic HTTP failure triage")
    parser.add_argument("fixture", type=Path, help="Exactly two strictly fictional JSONL cases")
    parser.add_argument("--out", type=Path, required=True, help="Local output directory")
    args = parser.parse_args(argv)
    try:
        result = run(args.fixture, args.out)
    except ScopeHold as exc:
        print(json.dumps({"status": "HOLD", "reason_code": exc.reason,
                          "real_api_calls": 0}, sort_keys=True))
        return 2
    except OSError:
        print(json.dumps({"status": "HOLD", "reason_code": "IO_ERROR",
                          "real_api_calls": 0}, sort_keys=True))
        return 2
    print(json.dumps({
        "status": result["status"],
        "cases": [{"case_id": case["case_id"],
                   "classification": case["classification"],
                   "attempts": case["attempts"]}
                  for case in result["cases"]],
        "actual_network_requests": 0, "real_recovery_confirmed": False,
        "attempts_jsonl_sha256": result["attempts_jsonl_sha256"],
    }, sort_keys=True))
    return 0

if __name__ == "__main__":
    sys.exit(cli())
