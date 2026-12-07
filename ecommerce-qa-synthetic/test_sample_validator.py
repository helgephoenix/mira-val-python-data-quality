#!/usr/bin/env python3
"""Offline unit tests of SYNTHETIC sample CSV validation; never a store test."""
from __future__ import annotations
import copy,csv,hashlib,pathlib,unittest
import validate_sample as v
ROOT=pathlib.Path(__file__).resolve().parent
class SyntheticPortfolioValidatorTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.cases=v.read_csv(ROOT,"synthetic_test_matrix.csv",v.MATRIX_FIELDS)
  cls.bugs=v.read_csv(ROOT,"synthetic_bug_reports.csv",v.BUG_FIELDS)
  cls.readme=(ROOT/"README.md").read_text(encoding="utf-8")
 def inputs(self):
  return copy.deepcopy(self.cases),copy.deepcopy(self.bugs),self.readme
 def rejected(self,mutator,reason=None):
  a,b,r=self.inputs()
  changed=mutator(a,b,r)
  if isinstance(changed,str):
   self.assertNotEqual(r,changed,"README negative test must actually mutate text")
   r=changed
  with self.assertRaises(v.DemoValidationError) as caught:
   v.validate_tables(a,b,r)
  if reason is not None:
   self.assertEqual(reason,str(caught.exception))
 def test_01_actual_validator_passes(self):
  x=v.validate_root(ROOT)
  self.assertEqual(x["status"],"VALID_SYNTHETIC_PORTFOLIO_DATA")
  self.assertGreaterEqual(x["checks_passed"],240)
 def test_02_synthetic_case_count_16(self):
  self.assertEqual(len(self.cases),16)
 def test_03_synthetic_bug_count_6(self):
  self.assertEqual(len(self.bugs),6)
 def test_04_illustrative_status_distribution(self):
  self.assertEqual(sum(r["synthetic_status"]=="SYNTHETIC_FAIL" for r in self.cases),6)
  self.assertEqual(sum(r["synthetic_status"]=="SYNTHETIC_PASS" for r in self.cases),10)
 def test_05_every_case_has_four_repro_steps(self):
  self.assertTrue(all(v.step_count(r["steps"])==4 for r in self.cases))
 def test_06_each_failing_case_linked(self):
  linked={x["bug_id"] for x in self.cases if x["synthetic_status"]=="SYNTHETIC_FAIL"}
  self.assertEqual(linked,{x["bug_id"] for x in self.bugs})
 def test_07_critical_payment_example_is_fictional(self):
  x=next(r for r in self.cases if r["case_id"]=="AQ-SYN-10")
  self.assertEqual(x["severity"],"CRITICAL")
  self.assertEqual(x["synthetic_status"],"SYNTHETIC_FAIL")
 def test_08_all_three_layers_covered(self):
  self.assertEqual({r["layer"] for r in self.cases},v.LAYERS)
 def test_09_validator_does_not_change_fixtures(self):
  files=[ROOT/"synthetic_test_matrix.csv",ROOT/"synthetic_bug_reports.csv",ROOT/"README.md"]
  old=[hashlib.sha256(p.read_bytes()).hexdigest() for p in files]
  v.validate_root(ROOT)
  self.assertEqual(old,[hashlib.sha256(p.read_bytes()).hexdigest() for p in files])
 def test_10_duplicate_case_rejected(self):
  self.rejected(lambda a,b,r:a[1].update(case_id=a[0]["case_id"]))
 def test_11_duplicate_bug_rejected(self):
  self.rejected(lambda a,b,r:b[1].update(bug_id=b[0]["bug_id"]))
 def test_12_orphan_bug_rejected(self):
  self.rejected(lambda a,b,r:b[0].update(case_id="AQ-SYN-99"))
 def test_13_missing_bug_id_rejected(self):
  self.rejected(lambda a,b,r:a[2].update(bug_id=""))
 def test_14_bug_on_passing_case_rejected(self):
  self.rejected(lambda a,b,r:a[0].update(bug_id="BUG-SYN-001"))
 def test_15_status_not_labeled_synthetic_rejected(self):
  self.rejected(lambda a,b,r:a[0].update(synthetic_status="PASS"))
 def test_16_severity_mismatch_rejected(self):
  self.rejected(lambda a,b,r:b[0].update(severity="LOW"))
 def test_17_priority_mismatch_rejected(self):
  self.rejected(lambda a,b,r:b[0].update(priority="P3"))
 def test_18_incomplete_repro_steps_rejected(self):
  self.rejected(lambda a,b,r:a[2].update(steps="1. Open | 2. Done"))
 def test_19_bug_repro_mismatch_rejected(self):
  self.rejected(lambda a,b,r:b[0].update(steps_to_reproduce=b[0]["steps_to_reproduce"]+" extra"))
 def test_20_expected_result_mismatch_rejected(self):
  self.rejected(lambda a,b,r:b[0].update(expected="Fictional expected value changed"))
 def test_21_observed_result_mismatch_rejected(self):
  self.rejected(lambda a,b,r:b[0].update(synthetic_actual="Fictional result changed"))
 def test_22_live_endpoint_rejected(self):
  self.rejected(lambda a,b,r:a[0].update(preconditions="Use https://live.example.com/checkout"))
 def test_23_live_credential_rejected(self):
  self.rejected(lambda a,b,r:a[0].update(preconditions="Unsafe rzp_live_not_real credential"))
 def test_24_missing_disclaimer_rejected(self):
  self.rejected(lambda a,b,r:r.replace("public, self-initiated portfolio sample","unverified marketing claim"),"Mandatory synthetic disclaimer")
 def test_25_missing_sandbox_disclaimer_rejected(self):
  self.rejected(lambda a,b,r:r.replace("did **not** call Razorpay","did call Razorpay"),"No sandbox use disclaimer")
 def test_26_missing_funded_milestone_gate_rejected(self):
  self.rejected(lambda a,b,r:r.replace("payment arrangements are agreed","payment is not discussed"),"Paid pilot and authorization gate")
 def test_27_invalid_layer_rejected(self):
  self.rejected(lambda a,b,r:a[0].update(layer="Real production endpoint"))
 def test_28_wrong_fictional_bug_state_rejected(self):
  self.rejected(lambda a,b,r:b[0].update(synthetic_state="REAL_CONFIRMED"))
 def test_29_empty_expected_rejected(self):
  self.rejected(lambda a,b,r:a[0].update(expected=""))
 def test_30_passing_case_severity_rejected(self):
  self.rejected(lambda a,b,r:a[0].update(severity="HIGH"))
 def test_31_unlinked_failure_rejected(self):
  self.rejected(lambda a,b,r:a[2].update(synthetic_status="SYNTHETIC_PASS"))
 def test_32_bug_environment_requires_test_double(self):
  self.rejected(lambda a,b,r:b[0].update(environment="Actual Razorpay API"))
 def test_33_bug_impact_required(self):
  self.rejected(lambda a,b,r:b[0].update(impact=""))
 def test_34_bug_remediation_required(self):
  self.rejected(lambda a,b,r:b[0].update(suggested_fix=""))
 def test_35_unknown_case_format_rejected(self):
  self.rejected(lambda a,b,r:a[0].update(case_id="REAL-01"))
 def test_36_lost_coverage_rejected(self):
  self.rejected(lambda a,b,r:[c.update(layer="Node.js API") for c in a if c["layer"]=="Next.js UI"])
 def test_37_missing_row_rejected(self):
  self.rejected(lambda a,b,r:a.pop())
 def test_38_extra_bug_row_rejected(self):
  self.rejected(lambda a,b,r:b.append(copy.deepcopy(b[0])))
 def test_39_incomplete_csv_header_rejected(self):
  with self.assertRaises(v.DemoValidationError):
   v.read_csv(ROOT,"synthetic_test_matrix.csv",v.MATRIX_FIELDS[:-1])
 def test_40_output_confirms_no_client_test(self):
  x=v.validate_root(ROOT)
  self.assertIs(x["real_website_tested"],False)
  self.assertIs(x["real_payment_confirmed"],False)
  self.assertIs(x["razorpay_sandbox_called"],False)
 def test_41_nonbinding_quote_guard(self):
  self.rejected(lambda a,b,r:r.replace("not an accepted customer contract","already an accepted paid customer contract"),"Quote clearly nonbinding")
 def test_42_client_delivery_disclaimer_guard(self):
  self.rejected(lambda a,b,r:r.replace("not a client delivery","a verified client delivery"),"Mandatory synthetic disclaimer")
 def test_43_milestone_acceptance_guard(self):
  self.rejected(lambda a,b,r:r.replace("Acceptance is the delivery of evidence","Acceptance is automatic"),"Milestone acceptance artifacts")
if __name__=="__main__":
 unittest.main(verbosity=2)
