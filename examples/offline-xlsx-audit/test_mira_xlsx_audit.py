#!/usr/bin/env python3
"""Independent offline Windows acceptance, synthetic-only and source-pinned public A40 workbook."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import zipfile
import xml.etree.ElementTree as ET
import mira_xlsx_audit as audit

ROOT = Path(__file__).resolve().parent
A40_ZIP = ROOT / "A40_FICTIONAL_FIRST25_XLSX_AUDIT_DEMO.zip"
EXPECTED_SHA = "840b04c6ba42e4ea40f298ca4bf0af8800ad4fe50c90bb06c99c5358173a5480"
BASE = {
    "[Content_Types].xml": b'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>',
    "xl/workbook.xml": b'<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>',
    "xl/_rels/workbook.xml.rels": b'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>',
    "xl/worksheets/sheet1.xml": b'''<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>
<row r="1"><c r="A1" t="inlineStr"><is><t>Name</t></is></c><c r="B1" t="inlineStr"><is><t>Amount</t></is></c><c r="C1" t="inlineStr"><is><t>Date</t></is></c></row>
<row r="2"><c r="A2" t="inlineStr"><is><t> Alice </t></is></c><c r="B2"><v>12.5</v></c><c r="C2" t="inlineStr"><is><t>2026-12-01</t></is></c></row>
<row r="3"><c r="A3" t="inlineStr"><is><t>Bob</t></is></c><c r="B3" t="inlineStr"><is><t>N/A</t></is></c><c r="C3" t="inlineStr"><is><t>02/12/2026</t></is></c></row>
<row r="4"><c r="A4" t="inlineStr"><is><t>Carol</t></is></c><c r="B4"><f>SUM(B2:B3)</f><v>12.5</v></c></row>
</sheetData></worksheet>'''
}


def zip_bytes(files):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w", zipfile.ZIP_DEFLATED) as z:
        for name, blob in files.items():
            z.writestr(name, blob)
    return stream.getvalue()


class Acceptance(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "synthetic.xlsx"

    def run_files(self, files=None):
        self.path.write_bytes(zip_bytes(BASE if files is None else files))
        return audit.inspect(self.path)

    def test_01_file_digest_correct(self):
        a = self.run_files()
        self.assertEqual(a["fileSHA256"], hashlib.sha256(self.path.read_bytes()).hexdigest())

    def test_02_row_count(self):
        self.assertEqual(self.run_files()["dataRows"], 3)

    def test_03_cell_count(self):
        self.assertEqual(self.run_files()["cellsAudited"], 11)

    def test_04_no_modification(self):
        self.assertFalse(self.run_files()["inputModified"])

    def test_05_no_values_exported(self):
        a = json.dumps(self.run_files())
        self.assertNotIn("Alice", a)
        self.assertNotIn("Carol", a)
        self.assertNotIn("12.5", a)
        self.assertFalse(json.loads(a)["valuesOrCustomerDataExported"])

    def test_06_whitespace_flag(self):
        self.assertIn({"code": "WHITESPACE_REVIEW", "position": "A2"}, self.run_files()["issues"])

    def test_07_mixed_type_flag(self):
        self.assertTrue(any(x["code"] == "MIXED_CELL_TYPES_REVIEW" and x["column"] == "B" for x in self.run_files()["issues"]))

    def test_08_date_format_flag(self):
        self.assertTrue(any(x["code"] == "MIXED_TEXT_DATE_FORMAT_REVIEW" and x["column"] == "C" for x in self.run_files()["issues"]))

    def test_09_formula_not_evaluated(self):
        self.assertIn({"code": "FORMULA_NOT_EVALUATED", "position": "B4"}, self.run_files()["issues"])

    def test_10_deterministic(self):
        self.run_files()
        self.assertEqual(audit.inspect(self.path), audit.inspect(self.path))

    def test_11_not_xlsx(self):
        self.assertRaises(audit.Hold, lambda: audit.inspect(self.path.with_suffix(".csv")))

    def test_12_zero_byte(self):
        self.path.write_bytes(b"")
        self.assertRaises(audit.Hold, lambda: audit.inspect(self.path))

    def test_13_oversize(self):
        with self.path.open("wb") as f:
            f.seek(audit.MAX_FILE)
            f.write(b"x")
        self.assertRaises(audit.Hold, lambda: audit.inspect(self.path))

    def test_14_bad_zip(self):
        self.path.write_bytes(b"not-a-zip")
        self.assertRaises(zipfile.BadZipFile, lambda: audit.inspect(self.path))

    def test_15_no_workbook(self):
        f = {k:v for k,v in BASE.items() if k != "xl/workbook.xml"}
        self.assertRaises(audit.Hold, lambda: self.run_files(f))

    def test_16_no_worksheet(self):
        f = dict(BASE)
        f["xl/workbook.xml"] = f["xl/workbook.xml"].replace(b"<sheet name=",b"<bad name=")
        self.assertRaises(audit.Hold, lambda: self.run_files(f))

    def test_17_external_relationship(self):
        f = dict(BASE)
        f["xl/_rels/workbook.xml.rels"] = f["xl/_rels/workbook.xml.rels"].replace(b'Target="worksheets/sheet1.xml"',b'Target="https://evil.example/x" TargetMode="External"')
        self.assertRaises(audit.Hold, lambda: self.run_files(f))

    def test_18_macro(self):
        f = dict(BASE)
        f["xl/vbaProject.bin"] = b"MACRO"
        self.assertRaises(audit.Hold, lambda: self.run_files(f))

    def test_19_external_links(self):
        f = dict(BASE)
        f["xl/externalLinks/externalLink1.xml"] = b"external"
        self.assertRaises(audit.Hold, lambda: self.run_files(f))

    def test_20_embedding(self):
        f = dict(BASE)
        f["xl/embeddings/oleObject1.bin"] = b"embedded"
        self.assertRaises(audit.Hold, lambda: self.run_files(f))

    def test_21_dot_dot_entry(self):
        f = dict(BASE)
        f["../danger.txt"] = b"danger"
        self.assertRaises(audit.Hold, lambda: self.run_files(f))

    def test_22_absolute_zip_entry(self):
        f = dict(BASE)
        f["/root/x"] = b"danger"
        self.assertRaises(audit.Hold, lambda: self.run_files(f))

    def test_23_drive_zip_entry(self):
        f = dict(BASE)
        f["C:/x"] = b"danger"
        self.assertRaises(audit.Hold, lambda: self.run_files(f))

    def test_24_entity_xml(self):
        f = dict(BASE)
        f["xl/workbook.xml"] = b'<!DOCTYPE x [<!ENTITY x SYSTEM "file:///etc/passwd">]>' + f["xl/workbook.xml"]
        self.assertRaises(audit.Hold, lambda: self.run_files(f))

    def test_25_duplicate_cell(self):
        f = dict(BASE)
        f["xl/worksheets/sheet1.xml"] = f["xl/worksheets/sheet1.xml"].replace(b"</row>",b'<c r="A1"><v>5</v></c></row>',1)
        self.assertRaises(audit.Hold, lambda: self.run_files(f))

    def test_26_mismatched_row(self):
        f = dict(BASE)
        f["xl/worksheets/sheet1.xml"] = f["xl/worksheets/sheet1.xml"].replace(b'r="A2"',b'r="A5"')
        self.assertRaises(audit.Hold, lambda: self.run_files(f))

    def test_27_invalid_cell_coordinate(self):
        f = dict(BASE)
        f["xl/worksheets/sheet1.xml"] = f["xl/worksheets/sheet1.xml"].replace(b'r="B2"',b'r="B0"')
        self.assertRaises(audit.Hold, lambda: self.run_files(f))

    def test_28_unsupported_cell_type(self):
        f = dict(BASE)
        f["xl/worksheets/sheet1.xml"] = f["xl/worksheets/sheet1.xml"].replace(b't="inlineStr"',b't="weird"',1)
        self.assertRaises(audit.Hold, lambda: self.run_files(f))

    def test_29_shared_string_invalid_index(self):
        f = dict(BASE)
        f["xl/worksheets/sheet1.xml"] = f["xl/worksheets/sheet1.xml"].replace(b'<c r="A2" t="inlineStr"><is><t> Alice </t></is></c>',b'<c r="A2" t="s"><v>5</v></c>')
        self.assertRaises(audit.Hold, lambda: self.run_files(f))

    def test_30_empty_sheet(self):
        f = dict(BASE)
        f["xl/worksheets/sheet1.xml"] = b'<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData/></worksheet>'
        self.assertRaises(audit.Hold, lambda: self.run_files(f))

    def test_31_unexpected_rel_id(self):
        f = dict(BASE)
        f["xl/workbook.xml"] = f["xl/workbook.xml"].replace(b'r:id="rId1"',b'r:id="rId999"')
        self.assertRaises(audit.Hold, lambda: self.run_files(f))

    def test_32_public_synthetic_A40_original(self):
        self.assertEqual(hashlib.sha256(A40_ZIP.read_bytes()).hexdigest(), EXPECTED_SHA)
        with zipfile.ZipFile(A40_ZIP) as z:
            self.path.write_bytes(z.read("FICTIONAL_ORIGINAL_FIRST25.xlsx"))
        a = audit.inspect(self.path)
        self.assertEqual(a["dataRows"], 25)
        self.assertFalse(a["inputModified"])
        self.assertFalse(a["valuesOrCustomerDataExported"])

    def test_33_public_synthetic_A40_normalized(self):
        with zipfile.ZipFile(A40_ZIP) as z:
            self.path.write_bytes(z.read("FICTIONAL_NORMALIZED_FIRST25.xlsx"))
        a = audit.inspect(self.path)
        self.assertEqual(a["dataRows"], 25)
        self.assertEqual(a["schema"], "mira.synthetic.xlsx.readonly_audit.v1")


if __name__ == "__main__":
    unittest.main(verbosity=2)
