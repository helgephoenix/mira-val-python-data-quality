"""C07 independent Windows/Python 3.12 stdlib unit tests; zero network."""
import copy
import hashlib
import json
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import offline_http_triage as q

HERE = Path(__file__).resolve().parent
SAMPLE = HERE / "synthetic_two_failures.jsonl"

def cases():
    return q.parse_fixture(SAMPLE.read_bytes())

def encoded(items):
    return ("\n".join(json.dumps(item, sort_keys=True) for item in items) + "\n").encode()

class C07Tests(unittest.TestCase):
    def setUp(self):
        self.items = cases()
        self.by_id = {x["case_id"]:x for x in self.items}

    def reject(self, items, reason):
        with self.assertRaises(q.ScopeHold) as err:
            q.analyze(encoded(items))
        self.assertEqual(err.exception.reason, reason)

    def test_01_two_distinct_cases(self):
        self.assertEqual(set(self.by_id), {"demo-orders","demo-inventory"})
        self.assertEqual(len(self.items),2)

    def test_02_503_then_200_simulated_recovery(self):
        report, trace = q.classify(self.by_id["demo-orders"])
        self.assertEqual(report["classification"], "SIMULATED_RECOVERY_AFTER_RETRY")
        self.assertEqual(report["attempts"], 2)
        self.assertEqual([x["observed_stub"] for x in trace], ["HTTP_503","HTTP_200"])
        self.assertEqual([x["decision"] for x in trace], ["SIMULATED_RETRY_ONCE","STOP"])
        self.assertFalse(report["real_recovery_confirmed"])

    def test_03_401_no_retry(self):
        report, trace = q.classify(self.by_id["demo-inventory"])
        self.assertEqual(report["classification"],"AUTH_HOLD_NO_RETRY")
        self.assertEqual(report["attempts"],1)
        self.assertEqual(trace[0]["decision"],"STOP")

    def test_04_deterministic_across_calls(self):
        first = q.analyze(SAMPLE.read_bytes())
        second = q.analyze(SAMPLE.read_bytes())
        self.assertEqual(first,second)

    def test_05_redact_all_request_header_values(self):
        events,report=q.analyze(SAMPLE.read_bytes())
        self.assertNotIn(b"SYNTHETIC-DEMO-NOT-CREDENTIAL",events)
        self.assertNotIn(b"demo-trace-only",events)
        self.assertIn(b'"Authorization":"[REDACTED]"',events)
        self.assertNotIn("SYNTHETIC-DEMO-NOT-CREDENTIAL",json.dumps(report))

    def test_06_redact_response_header_values(self):
        events,_=q.analyze(SAMPLE.read_bytes())
        self.assertNotIn(b'"Retry-After":"1"',events)
        self.assertNotIn(b'"WWW-Authenticate":"Synthetic"',events)
        self.assertIn(b'"WWW-Authenticate":"[REDACTED]"',events)

    def test_07_no_body_tags_or_sensitive_payloads_in_output(self):
        events,report=q.analyze(SAMPLE.read_bytes())
        self.assertNotIn(b"synthetic_unavailable",events)
        self.assertNotIn(b"synthetic_unauthorized",events)
        self.assertNotIn("synthetic_unavailable",json.dumps(report))

    def test_08_source_and_trace_sha(self):
        data=SAMPLE.read_bytes()
        events,report=q.analyze(data)
        self.assertEqual(report["replay_sha256"],hashlib.sha256(data).hexdigest())
        self.assertEqual(report["attempts_jsonl_sha256"],hashlib.sha256(events).hexdigest())

    def test_09_no_external_network_called(self):
        with mock.patch.object(socket.socket,"connect",side_effect=AssertionError("NETWORK FORBIDDEN")):
            events,report=q.analyze(SAMPLE.read_bytes())
        self.assertEqual(report["actual_network_requests"],0)
        self.assertTrue(all(not x["made_network_request"] for x in
                            [json.loads(x) for x in events.decode().splitlines()]))

    def test_10_timeout_one_then_200_recovery(self):
        items=copy.deepcopy(self.items)
        order=next(x for x in items if x["case_id"]=="demo-orders")
        order["steps"][0]={"kind":"timeout","status":None,"headers":{},
                           "elapsed_ms":500,"body_tag":"synthetic_timeout"}
        events,report=q.analyze(encoded(items))
        self.assertEqual(report["cases"][1]["classification"],"SIMULATED_RECOVERY_AFTER_RETRY")
        self.assertIn(b"SIMULATED_TIMEOUT",events)

    def test_11_two_timeouts_hold(self):
        items=copy.deepcopy(self.items)
        order=next(x for x in items if x["case_id"]=="demo-orders")
        step={"kind":"timeout","status":None,"headers":{},
              "elapsed_ms":500,"body_tag":"synthetic_timeout"}
        order["steps"]=[step,step.copy()]
        _,report=q.analyze(encoded(items))
        self.assertEqual(report["cases"][1]["classification"],"TIMEOUT_HOLD")

    def test_12_503_then_503_unresolved(self):
        items=copy.deepcopy(self.items)
        order=next(x for x in items if x["case_id"]=="demo-orders")
        order["steps"][1]["status"]=503
        order["steps"][1]["body_tag"]="synthetic_unavailable"
        _,report=q.analyze(encoded(items))
        self.assertEqual(report["cases"][1]["classification"],"SERVER_FAILURE_HOLD")

    def test_13_429_rate_limit_no_retry(self):
        items=copy.deepcopy(self.items)
        order=next(x for x in items if x["case_id"]=="demo-orders")
        order["steps"]=[{"kind":"response","status":429,"elapsed_ms":15,
                         "headers":{"Retry-After":"1"},"body_tag":"synthetic_rate_limit"}]
        _,report=q.analyze(encoded(items))
        self.assertEqual(report["cases"][1]["classification"],"RATE_LIMIT_HOLD_NO_RETRY")
        self.assertEqual(report["cases"][1]["attempts"],1)

    def test_14_403_auth_hold(self):
        items=copy.deepcopy(self.items)
        item=next(x for x in items if x["case_id"]=="demo-inventory")
        item["steps"][0]["status"]=403
        _,report=q.analyze(encoded(items))
        self.assertEqual(report["cases"][0]["classification"],"AUTH_HOLD_NO_RETRY")

    def test_15_400_client_error_hold(self):
        items=copy.deepcopy(self.items)
        item=next(x for x in items if x["case_id"]=="demo-inventory")
        item["steps"][0]["status"]=400
        item["steps"][0]["body_tag"]="synthetic_error"
        _,report=q.analyze(encoded(items))
        self.assertEqual(report["cases"][0]["classification"],"CLIENT_ERROR_HOLD")

    def test_16_true_status_boolean_invalid(self):
        items=copy.deepcopy(self.items)
        items[0]["steps"][0]["status"]=True
        self.reject(items,"UNKNOWN_HTTP_STATUS")

    def test_17_timeout_min_100_max_750(self):
        items=copy.deepcopy(self.items)
        items[0]["timeout_ms"]=99
        self.reject(items,"TIMEOUT_OUT_OF_BOUNDS")
        items[0]["timeout_ms"]=751
        self.reject(items,"TIMEOUT_OUT_OF_BOUNDS")
        items[0]["timeout_ms"]=True
        self.reject(items,"TIMEOUT_OUT_OF_BOUNDS")

    def test_18_elapsed_exceeds_timeout_rejected(self):
        items=copy.deepcopy(self.items)
        items[0]["steps"][0]["elapsed_ms"]=10000
        self.reject(items,"SIMULATED_TIMEOUT_BUDGET_EXCEEDED")

    def test_19_timeout_stub_must_match_budget(self):
        items=copy.deepcopy(self.items)
        items[0]["steps"][0]={"kind":"timeout","status":None,"elapsed_ms":1,
                              "headers":{},"body_tag":"synthetic_timeout"}
        self.reject(items,"INVALID_TIMEOUT_STUB")

    def test_20_unknown_status_rejected(self):
        items=copy.deepcopy(self.items)
        items[0]["steps"][0]["status"]=799
        self.reject(items,"UNKNOWN_HTTP_STATUS")

    def test_21_success_first_rejected_as_not_failure(self):
        items=copy.deepcopy(self.items)
        items[0]["steps"][0]["status"]=200
        items[0]["steps"][0]["body_tag"]="synthetic_ready"
        self.reject(items,"INITIAL_FAILURE_REQUIRED")

    def test_22_401_second_attempt_forbidden(self):
        items=copy.deepcopy(self.items)
        inv=next(x for x in items if x["case_id"]=="demo-inventory")
        inv["steps"].append(copy.deepcopy(inv["steps"][0]))
        self.reject(items,"UNSAFE_SECOND_ATTEMPT")

    def test_23_max_two_steps_enforced(self):
        items=copy.deepcopy(self.items)
        orders=next(x for x in items if x["case_id"]=="demo-orders")
        orders["steps"].append(copy.deepcopy(orders["steps"][0]))
        self.reject(items,"ONE_OR_TWO_SCRIPTED_STEPS_REQUIRED")

    def test_24_only_two_jsonl_records(self):
        with self.assertRaisesRegex(q.ScopeHold,"EXACT_TWO_JSONL_RECORDS"):
            q.parse_fixture(SAMPLE.read_bytes().splitlines()[0]+b"\n")

    def test_25_duplicate_case_ids_rejected(self):
        items=copy.deepcopy(self.items)
        items[1]=copy.deepcopy(items[0])
        self.reject(items,"REQUIRE_TWO_DISTINCT_FICTIONAL_CASES")

    def test_26_unknown_case_id_rejected(self):
        items=copy.deepcopy(self.items)
        items[0]["case_id"]="real-buyer-api"
        self.reject(items,"UNKNOWN_FICTIONAL_CASE")

    def test_27_external_http_url_rejected(self):
        items=copy.deepcopy(self.items)
        items[0]["path"]="https://real-api.example.com/orders"
        self.reject(items,"UNAPPROVED_TEST_ONLY_ROUTE")

    def test_28_post_not_allowed(self):
        items=copy.deepcopy(self.items)
        items[0]["method"]="POST"
        self.reject(items,"UNAPPROVED_TEST_ONLY_ROUTE")

    def test_29_unapproved_request_header_rejected(self):
        items=copy.deepcopy(self.items)
        items[0]["headers"]["Cookie"]="secret"
        self.reject(items,"UNAPPROVED_REQUEST_HEADERS")

    def test_30_non_synthetic_auth_rejected(self):
        items=copy.deepcopy(self.items)
        items[0]["headers"]["Authorization"]="Bearer customer-real-token"
        self.reject(items,"UNAPPROVED_REQUEST_HEADERS")

    def test_31_unapproved_response_header_rejected(self):
        items=copy.deepcopy(self.items)
        items[0]["steps"][0]["headers"]["Set-Cookie"]="sessionid=abc"
        self.reject(items,"UNAPPROVED_RESPONSE_HEADERS")

    def test_32_extra_schema_key_rejected(self):
        items=copy.deepcopy(self.items)
        items[0]["hostname"]="production.example.com"
        self.reject(items,"UNKNOWN_CASE_KEYS")

    def test_33_duplicate_json_object_keys_rejected(self):
        raw=SAMPLE.read_bytes()
        broken=raw.replace(b'"case_id":"demo-orders"',b'"case_id":"demo-orders","case_id":"demo-orders"',1)
        self.assertNotEqual(broken,raw)
        with self.assertRaisesRegex(q.ScopeHold,"DUPLICATE_JSON_KEYS"):
            q.parse_fixture(broken)

    def test_34_bom_supported(self):
        data=bytes((239,187,191))+SAMPLE.read_bytes()
        self.assertEqual(len(q.parse_fixture(data)),2)

    def test_35_invalid_utf8_rejected(self):
        with self.assertRaisesRegex(q.ScopeHold,"EXPECTED_UTF8"):
            q.parse_fixture(SAMPLE.read_bytes()+b"\xff")

    def test_36_large_file_rejected(self):
        with self.assertRaisesRegex(q.ScopeHold,"MAX_8192_BYTES"):
            q.parse_fixture(SAMPLE.read_bytes()+b" "*10000)

    def test_37_binary_data_rejected(self):
        with self.assertRaisesRegex(q.ScopeHold,"BINARY_INPUT"):
            q.parse_fixture(SAMPLE.read_bytes()+b"\x00")

    def test_38_input_unchanged_and_offline_reports_created(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            src=root/"synthetic.jsonl"
            out=root/"report"
            src.write_bytes(SAMPLE.read_bytes())
            before=q.sha(src.read_bytes())
            result=q.run(src,out)
            self.assertEqual(before,q.sha(src.read_bytes()))
            self.assertTrue((out/"attempts.jsonl").exists())
            self.assertEqual(result["events"],3)
            self.assertEqual(json.loads((out/"summary.json").read_text())["status"],
                             "SYNTHETIC_TRIAGE_COMPLETE")

    def test_39_cli_complete_exit_zero_and_no_real_calls(self):
        with tempfile.TemporaryDirectory() as td:
            p=subprocess.run([sys.executable,"-B",str(HERE/"offline_http_triage.py"),
                str(SAMPLE),"--out",str(Path(td)/"out")],text=True,
                capture_output=True,timeout=10)
            self.assertEqual(p.returncode,0,p.stderr)
            response=json.loads(p.stdout)
            self.assertEqual(response["status"],"SYNTHETIC_TRIAGE_COMPLETE")
            self.assertEqual(response["actual_network_requests"],0)

    def test_40_cli_nonexistent_file_holds_without_output(self):
        with tempfile.TemporaryDirectory() as td:
            missing=Path(td)/"missing.jsonl"
            p=subprocess.run([sys.executable,"-B",str(HERE/"offline_http_triage.py"),
                str(missing),"--out",str(Path(td)/"out")],text=True,
                capture_output=True,timeout=10)
            self.assertEqual(p.returncode,2)
            self.assertEqual(json.loads(p.stdout)["status"],"HOLD")
            self.assertFalse((Path(td)/"out").exists())

    def test_41_no_buyer_or_funding_claims(self):
        _,out=q.analyze(SAMPLE.read_bytes())
        for key in ("actual_network_requests","funding_verified",
                    "customer_api_recovery_verified","buyer_contacted",
                    "work_may_start","customer_data_used"):
            self.assertIn(key,out)
            self.assertFalse(out[key])

    def test_42_transport_queue_fails_closed(self):
        item=self.by_id["demo-inventory"]
        transport=q.DeterministicTransport(item["steps"])
        transport.request(item["method"],item["path"],item["headers"],item["timeout_ms"])
        with self.assertRaisesRegex(q.ScopeHold,"STUB_QUEUE_EXHAUSTED"):
            transport.request(item["method"],item["path"],item["headers"],item["timeout_ms"])

    def test_43_transport_no_external_route(self):
        item=self.by_id["demo-inventory"]
        transport=q.DeterministicTransport(item["steps"])
        with self.assertRaisesRegex(q.ScopeHold,"DISALLOWED_STUB_REQUEST"):
            transport.request("GET","https://buyer.example.com",{},500)

    def test_44_output_stable_against_unordered_header_insertion(self):
        items=copy.deepcopy(self.items)
        # Reordering input header keys must not change public redacted trace.
        inv=next(x for x in items if x["case_id"]=="demo-inventory")
        inv["headers"]={k:inv["headers"][k] for k in reversed(list(inv["headers"]))}
        first_events,first_summary=q.analyze(encoded(self.items))
        second_events,second_summary=q.analyze(encoded(items))
        self.assertEqual(first_events,second_events)
        self.assertEqual(first_summary["cases"],second_summary["cases"])

    def test_45_no_private_payloads_or_network_modules(self):
        source=(HERE/"offline_http_triage.py").read_text("utf-8")
        self.assertNotIn("urllib.request",source)
        self.assertNotIn("socket.socket(",source)
        self.assertNotIn("requests.get(",source)
        self.assertNotIn("subprocess.run(",source)

    def test_46_200_with_error_tag_rejected(self):
        items=copy.deepcopy(self.items)
        order=next(x for x in items if x["case_id"]=="demo-orders")
        order["steps"][1]["body_tag"]="synthetic_unavailable"
        self.reject(items,"INCONSISTENT_STATUS_BODY_TAG")

    def test_47_401_with_ready_tag_rejected(self):
        items=copy.deepcopy(self.items)
        item=next(x for x in items if x["case_id"]=="demo-inventory")
        item["steps"][0]["body_tag"]="synthetic_ready"
        self.reject(items,"INCONSISTENT_STATUS_BODY_TAG")

    def test_48_503_with_unauthorized_tag_rejected(self):
        items=copy.deepcopy(self.items)
        order=next(x for x in items if x["case_id"]=="demo-orders")
        order["steps"][0]["body_tag"]="synthetic_unauthorized"
        self.reject(items,"INCONSISTENT_STATUS_BODY_TAG")

if __name__=="__main__":
    unittest.main(verbosity=2)
