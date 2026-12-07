"""C08 independent stdlib Windows tests for fictional 10-product catalog QA."""
from __future__ import annotations
import csv
import hashlib
from html.parser import HTMLParser
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import catalog_guard as v

HERE=Path(__file__).resolve().parent
SAMPLE=HERE/"fictional_ten_products.csv"

def rows_of(raw=None):
    if raw is None:raw=SAMPLE.read_bytes()
    return list(csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline="")))

def encoded(table):
    dest=io.StringIO(newline="")
    writer=csv.writer(dest,lineterminator="\n")
    writer.writerows(table)
    return dest.getvalue().encode()

def mutate(row,field,value,raw=None):
    table=rows_of(raw)
    table[row][table[0].index(field)]=value
    return encoded(table)

def cleaned():
    table=rows_of()
    table[5][0]="SYN-005"
    table[7][table[0].index("image_file")]="art-007.svg"
    table[8][table[0].index("rights_status")]="DEMO_ORIGINAL"
    table[10][table[0].index("price")]="5.00"
    return encoded(table)

class CatalogTests(unittest.TestCase):
    def hold(self,raw,code):
        with self.assertRaises(v.SampleHold) as issue:
            v.analyze(raw)
        self.assertEqual(issue.exception.code,code)

    def test_01_exact_ten_fictional_input_rows(self):
        self.assertEqual(len(rows_of()),11)
        _,_,summary,_=v.analyze(SAMPLE.read_bytes())
        self.assertEqual(summary["row_count"],10)

    def test_02_six_rows_held_before_any_import(self):
        _,_,summary,accepted=v.analyze(SAMPLE.read_bytes())
        self.assertEqual(summary["status"],"HOLD_NOT_IMPORT_READY")
        self.assertEqual(summary["held_row_count"],6)
        self.assertEqual(len(accepted),4)

    def test_03_baseline_expected_issue_counts(self):
        _,_,summary,_=v.analyze(SAMPLE.read_bytes())
        self.assertEqual(summary["issues_by_code"],{
            "CURRENCY_NORMALIZED":3,"DUPLICATE_SKU":2,
            "IMAGE_RIGHTS_UNVERIFIED":1,"INVALID_PRICE":1,
            "PRICE_NORMALIZED":3,"PROHIBITED_IMAGE_REUSE":2})

    def test_04_duplicate_sku_both_records_held(self):
        _,_,summary,_=v.analyze(SAMPLE.read_bytes())
        self.assertIn("SYN-004",summary["held_synthetic_skus"])
        audit=v.analyze(SAMPLE.read_bytes())[0].decode()
        self.assertEqual(audit.count("DUPLICATE_SKU"),2)

    def test_05_image_reuse_both_records_held(self):
        audit,_,summary,_=v.analyze(SAMPLE.read_bytes())
        self.assertEqual(audit.decode().count("PROHIBITED_IMAGE_REUSE"),2)
        self.assertIn("SYN-006",summary["held_synthetic_skus"])
        self.assertIn("SYN-007",summary["held_synthetic_skus"])

    def test_06_unverified_image_rights_held(self):
        audit,_,summary,_=v.analyze(SAMPLE.read_bytes())
        self.assertIn("IMAGE_RIGHTS_UNVERIFIED",audit.decode())
        self.assertIn("SYN-008",summary["held_synthetic_skus"])

    def test_07_negative_price_held(self):
        audit,_,summary,_=v.analyze(SAMPLE.read_bytes())
        self.assertIn("INVALID_PRICE",audit.decode())
        self.assertIn("SYN-010",summary["held_synthetic_skus"])

    def test_08_safe_preview_contains_only_four_skus(self):
        _,raw,_,accepted=v.analyze(SAMPLE.read_bytes())
        parsed=list(csv.DictReader(io.StringIO(raw.decode())))
        self.assertEqual(len(parsed),4)
        self.assertEqual([x["sku"] for x in parsed],
                         ["SYN-001","SYN-002","SYN-003","SYN-009"])
        self.assertEqual(len(accepted),4)

    def test_09_price_comma_and_decimal_normalize(self):
        _,_,_,accepted=v.analyze(SAMPLE.read_bytes())
        self.assertEqual([x["price"] for x in accepted],
                         ["19.50","12.50","9.99","3.99"])

    def test_10_currency_uppercase_normalize(self):
        _,_,_,accepted=v.analyze(SAMPLE.read_bytes())
        self.assertEqual([x["currency"] for x in accepted],
                         ["USD","EUR","USD","EUR"])

    def test_11_stock_trim_normalize(self):
        _,_,_,accepted=v.analyze(mutate(1,"stock"," 3 "))
        self.assertEqual(accepted[0]["stock"],"3")

    def test_12_outputs_are_deterministic(self):
        a=v.analyze(SAMPLE.read_bytes())
        b=v.analyze(SAMPLE.read_bytes())
        self.assertEqual(a,b)

    def test_13_source_sha_and_audit_sha(self):
        src=SAMPLE.read_bytes()
        audit,preview,summary,_=v.analyze(src)
        self.assertEqual(summary["source_sha256"],hashlib.sha256(src).hexdigest())
        self.assertEqual(summary["audit_csv_sha256"],hashlib.sha256(audit).hexdigest())
        self.assertEqual(summary["safe_preview_csv_sha256"],hashlib.sha256(preview).hexdigest())

    def test_14_html_card_only_first_safe_row(self):
        _,_,summary,accepted=v.analyze(SAMPLE.read_bytes())
        page=v.listing_html(accepted[0],summary).decode()
        self.assertIn("Fictional Blue Sleeve",page)
        self.assertIn("USD 19.50",page)
        self.assertNotIn("Sand Pencil Case",page)
        self.assertEqual(page.count("<article "),1)

    def test_15_html_never_has_real_images_or_checkout(self):
        _,_,summary,accepted=v.analyze(SAMPLE.read_bytes())
        page=v.listing_html(accepted[0],summary).decode().lower()
        self.assertIn('data-publish="false"',page)
        self.assertIn("<svg ",page)
        self.assertNotIn("<img ",page)
        self.assertNotIn("<form",page)
        self.assertNotIn("<button",page)
        self.assertNotIn('src="http://',page)
        self.assertNotIn('src="https://',page)
        self.assertNotIn("fetch(",page)
        self.assertIn('data-original-photo-rights-verified="false"',page)
        self.assertIn("no import, publication or checkout",page)

    def test_16_html_reference_marks_rights_unverified(self):
        _,_,summary,accepted=v.analyze(SAMPLE.read_bytes())
        page=v.listing_html(accepted[0],summary).decode()
        self.assertIn("No image downloaded, used or licensed.",page)
        self.assertIn("Original synthetic placeholder art",page)

    def test_17_card_escaping_of_explicit_title(self):
        _,_,summary,accepted=v.analyze(SAMPLE.read_bytes())
        sample={**accepted[0],"title":"<script>alert(1)</script>"}
        page=v.listing_html(sample,summary).decode()
        self.assertNotIn("<script>",page)
        self.assertIn("&lt;script&gt;",page)

    def test_18_all_corrected_fixture_has_10_safe(self):
        _,_,summary,accepted=v.analyze(cleaned())
        self.assertEqual(summary["status"],"SYNTHETIC_PREVIEW_ONLY")
        self.assertEqual(summary["held_row_count"],0)
        self.assertEqual(len(accepted),10)

    def test_19_shared_image_allowed_only_explicit_yes(self):
        source=cleaned()
        table=rows_of(source)
        ix=table[0].index("image_file")
        reuse=table[0].index("image_reuse_allowed")
        table[7][ix]=table[6][ix]
        table[6][reuse]=table[7][reuse]="YES"
        _,_,summary,_=v.analyze(encoded(table))
        self.assertNotIn("PROHIBITED_IMAGE_REUSE",summary["issues_by_code"])

    def test_20_shared_image_with_one_no_holds_both(self):
        table=rows_of(cleaned())
        ix=table[0].index("image_file")
        reuse=table[0].index("image_reuse_allowed")
        table[7][ix]=table[6][ix]
        table[6][reuse]="YES"
        _,_,summary,_=v.analyze(encoded(table))
        self.assertEqual(summary["issues_by_code"]["PROHIBITED_IMAGE_REUSE"],2)

    def test_21_duplicate_immutable_sku_even_if_price_diff(self):
        fixed=cleaned()
        _,_,summary,_=v.analyze(mutate(2,"sku","SYN-001",fixed))
        self.assertEqual(summary["issues_by_code"]["DUPLICATE_SKU"],2)

    def test_22_unknown_rights_flag_holds_entire_fixture(self):
        self.hold(mutate(1,"rights_status","VERIFIED_LICENSE"),"RIGHTS_FLAG_UNSUPPORTED")

    def test_23_unverified_rights_row_holds(self):
        fixed=cleaned()
        _,_,summary,_=v.analyze(mutate(1,"rights_status","UNVERIFIED",fixed))
        self.assertEqual(summary["held_row_count"],1)

    def test_24_price_zero_is_rejected(self):
        fixed=cleaned()
        _,_,summary,_=v.analyze(mutate(1,"price","0",fixed))
        self.assertIn("INVALID_PRICE",summary["issues_by_code"])

    def test_25_price_scientific_not_guessed(self):
        fixed=cleaned()
        _,_,summary,_=v.analyze(mutate(1,"price","1e3",fixed))
        self.assertIn("INVALID_PRICE",summary["issues_by_code"])

    def test_26_price_ambiguous_grouping_is_rejected(self):
        fixed=cleaned()
        _,_,summary,_=v.analyze(mutate(1,"price","1,250.00",fixed))
        self.assertIn("INVALID_PRICE",summary["issues_by_code"])

    def test_27_price_more_than_two_decimal_places(self):
        fixed=cleaned()
        _,_,summary,_=v.analyze(mutate(1,"price","19.999",fixed))
        self.assertIn("INVALID_PRICE",summary["issues_by_code"])

    def test_28_currency_invalid_rejected_row(self):
        fixed=cleaned()
        _,_,summary,_=v.analyze(mutate(1,"currency","XYZ",fixed))
        self.assertIn("UNSUPPORTED_CURRENCY",summary["issues_by_code"])

    def test_29_stock_negative_rejected_row(self):
        fixed=cleaned()
        _,_,summary,_=v.analyze(mutate(1,"stock","-1",fixed))
        self.assertIn("INVALID_STOCK",summary["issues_by_code"])

    def test_30_stock_decimal_rejected_row(self):
        fixed=cleaned()
        _,_,summary,_=v.analyze(mutate(1,"stock","2.5",fixed))
        self.assertIn("INVALID_STOCK",summary["issues_by_code"])

    def test_31_nine_rows_global_hold(self):
        table=rows_of()
        table.pop()
        self.hold(encoded(table),"EXACTLY_TEN_ROWS_REQUIRED")

    def test_32_eleven_rows_global_hold(self):
        table=rows_of()
        row=table[1].copy()
        row[0]="SYN-011"
        table.append(row)
        self.hold(encoded(table),"EXACTLY_TEN_ROWS_REQUIRED")

    def test_33_wrong_header_global_hold(self):
        table=rows_of()
        table[0][1]="product_title"
        self.hold(encoded(table),"EXACT_NINE_COLUMN_HEADER_REQUIRED")

    def test_34_duplicate_header_global_hold(self):
        table=rows_of()
        table[0][1]="sku"
        self.hold(encoded(table),"EXACT_NINE_COLUMN_HEADER_REQUIRED")

    def test_35_unexpected_extra_column_global_hold(self):
        table=rows_of()
        table[1].append("extra")
        self.hold(encoded(table),"COLUMN_COUNT_MISMATCH")

    def test_36_actual_customer_sku_global_hold(self):
        self.hold(mutate(1,"sku","REAL-CUSTOMER-883"),"FICTIONAL_SKU_REQUIRED")

    def test_37_unsafe_url_global_hold(self):
        self.hold(mutate(1,"image_file","https://buyer.example/img.png"),"UNSAFE_OR_PRIVATE_CELL")

    def test_38_formula_cell_global_hold(self):
        self.hold(mutate(1,"title","=HYPERLINK()"),"UNSAFE_OR_PRIVATE_CELL")

    def test_39_email_like_cell_global_hold(self):
        self.hold(mutate(1,"description","person@example.org"),"UNSAFE_OR_PRIVATE_CELL")

    def test_40_multiline_cell_global_hold(self):
        self.hold(mutate(1,"title","Synthetic\nProduct"),"UNSAFE_OR_PRIVATE_CELL")

    def test_41_dangerous_html_text_global_hold(self):
        self.hold(mutate(1,"title","<script>alert(1)</script>"),
                  "FICTIONAL_TEXT_SCHEMA_REQUIRED")

    def test_42_relative_parent_image_path_rejected(self):
        self.hold(mutate(1,"image_file","../art-001.svg"),
                  "LOCAL_DEMO_IMAGE_FILENAME_REQUIRED")

    def test_43_invalid_utf8_global_hold(self):
        self.hold(SAMPLE.read_bytes()+b"\xff","UTF8_REQUIRED")

    def test_44_binary_global_hold(self):
        self.hold(SAMPLE.read_bytes()+b"\x00","BINARY_INPUT")

    def test_45_over_32kb_global_hold(self):
        self.hold(SAMPLE.read_bytes()+b" " * 33000,"OVER_SYNTHETIC_32KB")

    def test_46_bom_utf8_supported(self):
        raw=bytes((239,187,191))+SAMPLE.read_bytes()
        self.assertEqual(v.analyze(raw)[2]["row_count"],10)

    def test_47_cli_expected_hold_exit_one(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/"output"
            proc=subprocess.run([sys.executable,"-B",str(HERE/"catalog_guard.py"),
                str(SAMPLE),"--out",str(out)],text=True,capture_output=True,timeout=10)
            self.assertEqual(proc.returncode,1,proc.stderr)
            report=json.loads(proc.stdout)
            self.assertEqual(report["held_rows"],6)
            self.assertFalse(report["real_store_published"])
            self.assertTrue((out/"listing_card.html").exists())

    def test_48_cli_corrected_exit_zero(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/"clean.csv"
            src.write_bytes(cleaned())
            proc=subprocess.run([sys.executable,"-B",str(HERE/"catalog_guard.py"),
                str(src),"--out",str(Path(td)/"out")],text=True,
                capture_output=True,timeout=10)
            self.assertEqual(proc.returncode,0,proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["safe_preview_rows"],10)

    def test_49_cli_real_sku_holds_no_output(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/"unsafe.csv"
            src.write_bytes(mutate(1,"sku","CUSTOMER-123"))
            out=Path(td)/"out"
            proc=subprocess.run([sys.executable,"-B",str(HERE/"catalog_guard.py"),
                str(src),"--out",str(out)],capture_output=True,
                text=True,timeout=10)
            self.assertEqual(proc.returncode,2)
            self.assertIn("FICTIONAL_SKU_REQUIRED",proc.stdout)
            self.assertFalse(out.exists())

    def test_50_source_unchanged_after_cli(self):
        with tempfile.TemporaryDirectory() as td:
            src=Path(td)/"source.csv"
            src.write_bytes(SAMPLE.read_bytes())
            before=hashlib.sha256(src.read_bytes()).hexdigest()
            v.run(src,Path(td)/"out")
            self.assertEqual(hashlib.sha256(src.read_bytes()).hexdigest(),before)

    def test_51_three_output_hashes_match(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)/"out"
            result=v.run(SAMPLE,folder)
            self.assertEqual(result["audit_csv_sha256"],v.sha((folder/"audit.csv").read_bytes()))
            self.assertEqual(result["safe_preview_csv_sha256"],
                             v.sha((folder/"preview.csv").read_bytes()))
            self.assertEqual(result["listing_html_sha256"],
                             v.sha((folder/"listing_card.html").read_bytes()))

    def test_52_only_four_outputs_generated(self):
        with tempfile.TemporaryDirectory() as td:
            folder=Path(td)/"out"
            v.run(SAMPLE,folder)
            self.assertEqual({x.name for x in folder.iterdir()},
                             {"summary.json","listing_card.html","audit.csv","preview.csv"})

    def test_53_no_contract_or_rights_attestation(self):
        report=v.analyze(SAMPLE.read_bytes())[2]
        for k in ("image_rights_verified_for_real_buyer","customer_data_used",
                  "buyer_contract_verified","customer_images_reused",
                  "real_store_published","work_may_start"):
            self.assertIs(report[k],False)

    def test_54_published_synthetic_demo_matches_current_source(self):
        audit,preview,summary,accepted=v.analyze(SAMPLE.read_bytes())
        demo=HERE/"demo_output"
        # Git may checkout text demo outputs as CRLF on Windows. The source
        # contract compares their canonical UTF-8 LF content, not host EOLs.
        self.assertEqual((demo/"audit.csv").read_bytes().replace(b"\r\n",b"\n"),audit)
        self.assertEqual((demo/"preview.csv").read_bytes().replace(b"\r\n",b"\n"),preview)
        self.assertEqual((demo/"listing_card.html").read_bytes().replace(b"\r\n",b"\n"),
                         v.listing_html(accepted[0],summary))
        expected={**summary,
                  "listing_html_sha256":v.sha((demo/"listing_card.html").read_bytes().replace(b"\r\n",b"\n")),
                  "output_file_count":4}
        published=json.loads((demo/"summary.json").read_text("utf-8"))
        # The source_SHA256 genuinely changes if the same CSV bytes are CRLF
        # on Windows. The committed synthetic sample receipt pins LF source.
        self.assertEqual(published["source_sha256"],
                         v.sha(SAMPLE.read_bytes().replace(b"\r\n",b"\n")))
        self.assertEqual({k:x for k,x in published.items() if k!="source_sha256"},
                         {k:x for k,x in expected.items() if k!="source_sha256"})

    def test_55_audit_row_severity_and_no_real_client_claim(self):
        audit,_,summary,_=v.analyze(SAMPLE.read_bytes())
        records=list(csv.DictReader(io.StringIO(audit.decode())))
        self.assertEqual(len(records),12)
        self.assertTrue(all(x["synthetic_sku"].startswith("SYN-") for x in records))
        self.assertEqual(sum(x["severity"]=="HIGH" for x in records),6)
        self.assertEqual(summary["work_may_start"],False)

    def test_56_one_page_offer_requires_rights_and_funding(self):
        offer=(HERE/"C08_ONE_PAGE_BUYER_PACKET_UNSENT.md").read_text("utf-8")
        for phrase in ("USD 49","UNSENT","written permission","funded milestone",
                       "No guarantee","only fictional data"):
            self.assertIn(phrase,offer)

    def test_57_windows_crlf_synthetic_source_schema_invariant(self):
        canonical=SAMPLE.read_bytes().replace(b"\r\n",b"\n")
        as_windows=canonical.replace(b"\n",b"\r\n")
        lf=v.analyze(canonical)
        crlf=v.analyze(as_windows)
        # Source hashes properly differ, but both CSV/HTML results must agree.
        self.assertEqual(lf[0],crlf[0])
        self.assertEqual(lf[1],crlf[1])
        self.assertEqual(lf[2]["held_row_count"],crlf[2]["held_row_count"])
        self.assertEqual(lf[2]["safe_preview_row_count"],crlf[2]["safe_preview_row_count"])

if __name__=="__main__":
    unittest.main(verbosity=2)
