"""C05 static and CLI regression tests on fictional HTML/SVG only."""
from __future__ import annotations
import csv, hashlib, io, json, subprocess, sys, tempfile, unittest
from pathlib import Path
import validate_card as v

ROOT=Path(__file__).resolve().parent
SAFE=ROOT/"index.html"
BROKEN=ROOT/"synthetic_broken.html"
SVG=ROOT/"product-art.svg"
SIX={"CHECKOUT_ENABLED","DISCOUNT_INCONSISTENT","IMAGE_ALT_MISSING",
     "IMAGE_RIGHTS_UNVERIFIED","OUT_OF_STOCK_PREVIEW_ENABLED","RADIO_LABEL_MISSING"}
class ProductCardTests(unittest.TestCase):
 def check(self,raw=None,svg=None):
  return v.analyze(raw if raw is not None else SAFE.read_bytes(),
                   svg if svg is not None else SVG.read_bytes())
 def change(self,old,new,source=None):
  raw=(source if source is not None else SAFE.read_bytes()).decode("utf-8").replace("\r\n","\n")
  self.assertEqual(raw.count(old),1,"mutation must match exactly once")
  return raw.replace(old,new,1).encode("utf-8")
 def expect(self,old,new,code):
  codes,_=self.check(self.change(old,new))
  self.assertIn(code,codes)

 def test_01_original_safe_fixture_passes(self):
  codes,r=self.check()
  self.assertEqual(codes,[])
  self.assertEqual(r["status"],"PASS")
  self.assertEqual(r["issue_count"],0)
 def test_02_synthetic_broken_exactly_six(self):
  codes,r=self.check(BROKEN.read_bytes())
  self.assertEqual(set(codes),SIX)
  self.assertEqual(r["status"],"SYNTHETIC_BUGS")
 def test_03_declared_bug_report_matches_checker(self):
  content=(ROOT/"synthetic_bug_reports.csv").read_bytes().replace(b"\r\n",b"\n")
  codes,_=self.check(BROKEN.read_bytes())
  self.assertEqual(content,v.issues_csv(codes))
 def test_04_bug_report_has_severity_and_steps(self):
  rows=list(csv.DictReader(io.StringIO((ROOT/"synthetic_bug_reports.csv").read_text("utf-8"))))
  self.assertEqual(len(rows),6)
  self.assertEqual({x["issue_code"] for x in rows},SIX)
  self.assertTrue(all(x["severity"] in {"HIGH","MEDIUM"} and
                      len(x["reproduction_steps"])>25 and
                      len(x["expected"])>15 and len(x["synthetic_observed"])>15
                      for x in rows))
 def test_05_list_price_change_detected(self):
  self.expect('data-list-cents="5000"','data-list-cents="6000"',"PRICE_VALUE_INVALID")
 def test_06_sale_display_change_detected(self):
  self.expect('>$40.00</output>','>$41.00</output>',"PRICE_VALUE_INVALID")
 def test_07_percent_display_change_detected(self):
  self.expect('>20% off</span>','>25% off</span>',"DISCOUNT_INCONSISTENT")
 def test_08_percent_metadata_change_detected(self):
  self.expect('data-discount-pct="20"','data-discount-pct="19"',"PRICE_VALUE_INVALID")
 def test_09_empty_alt_detected(self):
  self.expect('alt="Original vector illustration of a fictional blue notebook sleeve"',
              'alt=""',"IMAGE_ALT_MISSING")
 def test_10_missing_rights_flag_detected(self):
  self.expect('data-image-rights="original-synthetic"',
              'data-image-rights="unclear"',"IMAGE_RIGHTS_UNVERIFIED")
 def test_11_missing_license_detected(self):
  self.expect('data-image-license="Mira Val original demo art"',
              'data-image-license=""',"IMAGE_RIGHTS_UNVERIFIED")
 def test_12_nonlocal_image_detected(self):
  self.expect('src="product-art.svg"','src="external.svg"',"IMAGE_SOURCE_UNSAFE")
 def test_13_modified_svg_external_reference_detected(self):
  bad=SVG.read_bytes().replace(b"</svg>",b'<image href="external.png"/></svg>')
  codes,_=self.check(svg=bad)
  self.assertIn("IMAGE_SOURCE_UNSAFE",codes)
 def test_14_missing_radio_label_detected(self):
  self.expect('<label for="shade-forest">Forest</label>',"","RADIO_LABEL_MISSING")
 def test_15_radio_name_mutation_detected(self):
  self.expect('id="shade-blue" type="radio" name="shade"',
              'id="shade-blue" type="radio" name="color"',"KEYBOARD_SELECTION_INVALID")
 def test_16_radio_wrong_id_detected(self):
  self.expect('id="shade-blue" type="radio"','id="incorrect" type="radio"',
              "KEYBOARD_SELECTION_INVALID")
 def test_17_missing_checked_detected(self):
  self.expect('data-stock="0" checked','data-stock="0"',"KEYBOARD_SELECTION_INVALID")
 def test_18_multiple_checked_detected(self):
  self.expect('data-stock="4"><label','data-stock="4" checked><label',
              "KEYBOARD_SELECTION_INVALID")
 def test_19_stock_negative_detected(self):
  self.expect('data-stock="4"','data-stock="-1"',"STOCK_DATA_INVALID")
 def test_20_stock_fraction_detected(self):
  self.expect('data-stock="2"','data-stock="2.5"',"STOCK_DATA_INVALID")
 def test_21_zero_stock_preview_enabled_detected(self):
  self.expect('id="preview-btn" type="button" disabled aria-describedby=',
              'id="preview-btn" type="button" aria-describedby=',
              "OUT_OF_STOCK_PREVIEW_ENABLED")
 def test_22_live_region_removed_detected(self):
  self.expect('id="stock-message" role="status" aria-live="polite"',
              'id="stock-message" aria-live="polite"',
              "STOCK_FEEDBACK_INACCESSIBLE")
 def test_23_aria_describedby_removed_detected(self):
  self.expect('aria-describedby="stock-message">Preview',
              '>Preview',"STOCK_FEEDBACK_INACCESSIBLE")
 def test_24_checkout_enabled_detected(self):
  self.expect('id="checkout-btn" type="button" disabled aria-disabled="true"',
              'id="checkout-btn" type="button" aria-disabled="true"',
              "CHECKOUT_ENABLED")
 def test_25_checkout_aria_disabled_wrong_detected(self):
  self.expect('disabled aria-disabled="true">Checkout',
              'disabled aria-disabled="false">Checkout',"CHECKOUT_ENABLED")
 def test_26_submit_type_rejected(self):
  self.expect('id="preview-btn" type="button"','id="preview-btn" type="submit"',
              "BUTTON_TYPE_INVALID")
 def test_27_js_change_listener_required(self):
  self.expect('addEventListener("change", syncSelection)',
              'addEventListener("click", syncSelection)',
              "KEYBOARD_SELECTION_INVALID")
 def test_28_js_stock_condition_required(self):
  self.expect('Number.isInteger(stock) && stock > 0',
              'stock >= 0',"JS_STOCK_GUARD_MISSING")
 def test_29_js_preview_disabling_required(self):
  self.expect('previewButton.disabled = !available;',
              'previewButton.disabled = false;',"JS_STOCK_GUARD_MISSING")
 def test_30_js_checkout_disabling_required(self):
  self.expect('checkoutButton.disabled = true;\n      statusMessage.textContent',
              'checkoutButton.disabled = false;\n      statusMessage.textContent',
              "JS_STOCK_GUARD_MISSING")
 def test_31_checkout_listener_forbidden(self):
  html=SAFE.read_bytes().decode("utf-8").replace("\r\n","\n")
  altered=html.replace('syncSelection();\n  </script>',
                       'checkoutButton.addEventListener("click", ()=>{});\n    syncSelection();\n  </script>')
  self.assertNotEqual(altered,html)
  self.assertIn("JS_STOCK_GUARD_MISSING",self.check(altered.encode())[0])
 def test_32_fetch_call_rejected(self):
  self.expect('syncSelection();\n  </script>',
              'fetch("/demo"); syncSelection();\n  </script>',"EXTERNAL_IO_DETECTED")
 def test_33_form_rejected(self):
  self.expect('<main data-synthetic="true">','<form></form><main data-synthetic="true">',
              "EXTERNAL_IO_DETECTED")
 def test_34_external_anchor_rejected(self):
  self.expect('<main data-synthetic="true">','<a href="https://store.example">shop</a><main data-synthetic="true">',
              "EXTERNAL_IO_DETECTED")
 def test_35_missing_csp_rejected(self):
  self.expect("default-src 'none';","default-src 'self';","CSP_MISSING")
 def test_36_missing_synthetic_mark_rejected(self):
  self.expect('data-synthetic="true"','data-synthetic="false"',"SYNTHETIC_NOTICE_MISSING")
 def test_37_null_byte_holds(self):
  with self.assertRaisesRegex(v.InputHold,"BINARY_ASSET"):
   self.check(SAFE.read_bytes()+b"\x00")
 def test_38_invalid_utf8_holds(self):
  with self.assertRaisesRegex(v.InputHold,"EXPECTED_UTF8"):
   self.check(SAFE.read_bytes()+b"\xff")
 def test_39_oversize_holds(self):
  with self.assertRaisesRegex(v.InputHold,"OVERSIZE_SYNTHETIC_ASSET"):
   self.check(SAFE.read_bytes()+b" "*81000)
 def test_40_cli_clean_exit_zero(self):
  with tempfile.TemporaryDirectory() as td:
   p=subprocess.run([sys.executable,"-B",str(ROOT/"validate_card.py"),
                     str(SAFE),"--out",str(Path(td)/"out")],
                    text=True,capture_output=True,timeout=10)
   self.assertEqual(p.returncode,0,p.stderr)
   self.assertEqual(json.loads(p.stdout)["status"],"PASS")
   self.assertEqual(len((Path(td)/"out"/"bugs.csv").read_text().splitlines()),1)
 def test_41_cli_broken_exit_one_with_six_bugs(self):
  with tempfile.TemporaryDirectory() as td:
   p=subprocess.run([sys.executable,"-B",str(ROOT/"validate_card.py"),
                     str(BROKEN),"--out",str(Path(td)/"out")],
                    text=True,capture_output=True,timeout=10)
   self.assertEqual(p.returncode,1,p.stderr)
   info=json.loads(p.stdout)
   self.assertEqual(info["issue_count"],6)
   self.assertEqual((Path(td)/"out"/"bugs.csv").read_bytes(),
                    (ROOT/"synthetic_bug_reports.csv").read_bytes().replace(b"\r\n",b"\n"))
 def test_42_cli_missing_source_holds_without_output(self):
  with tempfile.TemporaryDirectory() as td:
   p=subprocess.run([sys.executable,"-B",str(ROOT/"validate_card.py"),
                     str(Path(td)/"does-not-exist.html"),"--out",str(Path(td)/"out")],
                    text=True,capture_output=True,timeout=10)
   self.assertEqual(p.returncode,2)
   self.assertEqual(json.loads(p.stdout)["status"],"HOLD")
   self.assertFalse((Path(td)/"out").exists())
 def test_43_original_fixtures_unchanged(self):
  before=[hashlib.sha256(x.read_bytes()).hexdigest() for x in (SAFE,BROKEN,SVG)]
  self.check()
  self.check(BROKEN.read_bytes())
  after=[hashlib.sha256(x.read_bytes()).hexdigest() for x in (SAFE,BROKEN,SVG)]
  self.assertEqual(before,after)
 def test_44_no_real_store_or_payment_claims(self):
  for raw in (SAFE.read_bytes(),BROKEN.read_bytes()):
   _,result=self.check(raw)
   for field in ("real_store_tested","checkout_performed","external_requests_made",
                 "buyer_contract_verified","funding_verified","browser_keyboard_events_executed"):
    self.assertIs(result[field],False)
 def test_45_native_radio_keyboard_contract_present(self):
  text=SAFE.read_text("utf-8")
  self.assertIn('<legend>Choose a fictional shade',text)
  self.assertEqual(text.count('type="radio" name="shade"'),3)
  self.assertIn('addEventListener("change", syncSelection)',text)
  self.assertIn('previewButton.disabled = !available;',text)
  self.assertEqual(text.count('checkoutButton.disabled = true;'),2)

 def test_46_git_windows_crlf_checkout_supported(self):
  # Git may checkout text fixtures as CRLF on Windows; semantics must not drift.
  html_lf=SAFE.read_bytes().replace(b"\r\n",b"\n")
  html_crlf=html_lf.replace(b"\n",b"\r\n")
  broken_lf=BROKEN.read_bytes().replace(b"\r\n",b"\n")
  broken_crlf=broken_lf.replace(b"\n",b"\r\n")
  csv_lf=(ROOT/"synthetic_bug_reports.csv").read_bytes().replace(b"\r\n",b"\n")
  self.assertEqual(self.check(html_crlf)[0],[])
  broken_codes,_=self.check(broken_crlf)
  self.assertEqual(set(broken_codes),SIX)
  self.assertEqual(v.issues_csv(broken_codes),csv_lf)

if __name__=="__main__":
 unittest.main(verbosity=2)
