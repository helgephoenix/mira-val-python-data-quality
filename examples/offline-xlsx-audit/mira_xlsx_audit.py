#!/usr/bin/env python3
"""Offline, read-only XLSX structural audit. Synthetic demos only; no cell values in output.
Python 3.12 stdlib; no network, package installs or workbook modification.
"""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
import stat
import xml.etree.ElementTree as ET
import zipfile

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
REL = "{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
PKG = "{http://schemas.openxmlformats.org/package/2006/relationships}"
MAX_FILE = 8 * 1024 * 1024
MAX_UNCOMPRESSED = 16 * 1024 * 1024
MAX_ENTRIES = 256
MAX_CELLS = 25000
PATTERN_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PATTERN_SLASH = re.compile(r"^\d{2}/\d{2}/\d{4}$")


class Hold(ValueError):
    pass


def _xml(payload: bytes):
    if b"<!DOCTYPE" in payload.upper() or b"<!ENTITY" in payload.upper():
        raise Hold("UNSAFE_XML_ENTITY")
    try:
        return ET.fromstring(payload)
    except ET.ParseError as exc:
        raise Hold("INVALID_XML") from exc


def _parts(z: zipfile.ZipFile):
    infos = z.infolist()
    if len(infos) > MAX_ENTRIES:
        raise Hold("ARCHIVE_ENTRY_LIMIT")
    names = [i.filename for i in infos]
    if len(names) != len(set(names)):
        raise Hold("DUPLICATE_ARCHIVE_ENTRY")
    if any(n.startswith("/") or ":" in n or "\\" in n or ".." in PurePosixPath(n).parts for n in names):
        raise Hold("INVALID_ARCHIVE_PATH")
    if any(stat.S_IFMT(i.external_attr >> 16) == stat.S_IFLNK for i in infos):
        raise Hold("ARCHIVE_SYMLINK")
    if sum(i.file_size for i in infos) > MAX_UNCOMPRESSED:
        raise Hold("ARCHIVE_INFLATE_LIMIT")
    if any(i.flag_bits & 0x1 for i in infos):
        raise Hold("ENCRYPTED_ARCHIVE")
    if any("vbaproject.bin" in n.lower() or "externallinks/" in n.lower() or "embeddings/" in n.lower() for n in names):
        raise Hold("UNSUPPORTED_ACTIVE_OR_EXTERNAL_CONTENT")
    if z.testzip() is not None:
        raise Hold("ARCHIVE_CRC_ERROR")
    for n in names:
        if n.endswith(".rels"):
            rels = _xml(z.read(n))
            if any(e.get("TargetMode") == "External" for e in rels):
                raise Hold("EXTERNAL_RELATIONSHIP")
    return set(names)


def _shared_strings(z: zipfile.ZipFile, names: set[str]):
    if "xl/sharedStrings.xml" not in names:
        return []
    root = _xml(z.read("xl/sharedStrings.xml"))
    return ["".join(el.itertext()) for el in root.findall(NS + "si")]


def _first_sheet(z: zipfile.ZipFile, names: set[str]):
    workbook = "xl/workbook.xml"
    relpath = "xl/_rels/workbook.xml.rels"
    if workbook not in names or relpath not in names:
        raise Hold("NO_WORKBOOK_MANIFEST")
    w = _xml(z.read(workbook))
    sheets = w.findall(".//" + NS + "sheet")
    if not sheets:
        raise Hold("NO_WORKSHEET")
    target_id = sheets[0].get(REL + "id")
    rels = _xml(z.read(relpath))
    targets = [el.get("Target", "") for el in rels if el.get("Id") == target_id]
    if len(targets) != 1:
        raise Hold("AMBIGUOUS_SHEET_TARGET")
    raw = targets[0]
    if raw.startswith("/"):
        resolved = raw.lstrip("/")
    else:
        resolved = str(PurePosixPath("xl") / raw)
    if ".." in PurePosixPath(resolved).parts or resolved not in names:
        raise Hold("UNSAFE_OR_MISSING_WORKSHEET")
    return resolved


def inspect(path: Path):
    path = Path(path)
    if not path.is_file() or path.suffix.lower() != ".xlsx":
        raise Hold("NOT_A_LOCAL_XLSX")
    if path.stat().st_size > MAX_FILE or path.stat().st_size == 0:
        raise Hold("FILE_SIZE_OUT_OF_SCOPE")
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    issues = []
    cells_by_col = {}
    row_numbers = set()
    seen_positions = set()
    with zipfile.ZipFile(path, "r") as z:
        names = _parts(z)
        strings = _shared_strings(z, names)
        sheet = _xml(z.read(_first_sheet(z, names)))
        rows = sheet.findall(".//" + NS + "sheetData/" + NS + "row")
        if len(rows) > 5000:
            raise Hold("ROW_LIMIT")
        for row in rows:
            row_n = int(row.get("r", "0"))
            if row_n < 1 or row_n > 5001 or row_n in row_numbers:
                raise Hold("ROW_NUMBER_INVALID")
            row_numbers.add(row_n)
            for cell in row.findall(NS + "c"):
                pos = cell.get("r", "")
                if not re.fullmatch(r"[A-Z]{1,3}[1-9][0-9]{0,4}", pos) or pos in seen_positions:
                    raise Hold("CELL_POSITION_INVALID")
                seen_positions.add(pos)
                if len(seen_positions) > MAX_CELLS:
                    raise Hold("CELL_LIMIT")
                if int(re.search(r"\d+$", pos).group()) != row_n:
                    raise Hold("CELL_ROW_MISMATCH")
                col = re.match(r"[A-Z]+", pos).group()
                typ = cell.get("t", "n")
                value_node = cell.find(NS + "v")
                value = value_node.text if value_node is not None else ""
                formula = cell.find(NS + "f") is not None
                if formula:
                    issues.append({"code": "FORMULA_NOT_EVALUATED", "position": pos})
                if typ == "s":
                    try:
                        value = strings[int(value)]
                    except (ValueError, IndexError, TypeError) as exc:
                        raise Hold("SHARED_STRING_INDEX_INVALID") from exc
                    category = "text"
                elif typ == "inlineStr":
                    inline = cell.find(NS + "is")
                    value = "".join(inline.itertext()) if inline is not None else ""
                    category = "text"
                elif typ in ("str", "e"):
                    category = "text"
                elif typ in ("n", "b"):
                    category = "number" if value not in (None, "") else "blank"
                else:
                    raise Hold("UNSUPPORTED_CELL_TYPE")
                value = value or ""
                if category == "text" and value.strip() != value:
                    issues.append({"code": "WHITESPACE_REVIEW", "position": pos})
                if row_n > 1 and value:
                    cells_by_col.setdefault(col, []).append((pos, category, value))
    if not row_numbers:
        raise Hold("EMPTY_WORKSHEET")
    for col, entries in sorted(cells_by_col.items()):
        categories = {x[1] for x in entries if x[1] != "blank"}
        if "number" in categories and "text" in categories:
            issues.append({"code": "MIXED_CELL_TYPES_REVIEW", "column": col, "positions": [x[0] for x in entries]})
        date_styles = set()
        for _, cat, value in entries:
            if cat == "text" and PATTERN_ISO.fullmatch(value):
                date_styles.add("iso")
            elif cat == "text" and PATTERN_SLASH.fullmatch(value):
                date_styles.add("slash")
        if len(date_styles) >= 2:
            issues.append({"code": "MIXED_TEXT_DATE_FORMAT_REVIEW", "column": col})
    after = hashlib.sha256(path.read_bytes()).hexdigest()
    if before != after:
        raise Hold("INPUT_CHANGED_DURING_READ")
    return {
        "schema": "mira.synthetic.xlsx.readonly_audit.v1",
        "fileSHA256": before,
        "sheetCountAudited": 1,
        "rowsIncludingHeader": len(row_numbers),
        "dataRows": sum(x > 1 for x in row_numbers),
        "cellsAudited": len(seen_positions),
        "issues": sorted(issues, key=lambda x: (x["code"], x.get("position", ""), x.get("column", ""))),
        "valuesOrCustomerDataExported": False,
        "inputModified": False,
        "note": "Potential issues only; no automatic edits, inference, or formula evaluation."
    }


def main():
    parser = argparse.ArgumentParser(description="Offline XLSX diagnostic; no mutations.")
    parser.add_argument("xlsx", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(inspect(args.xlsx), ensure_ascii=True, sort_keys=True))
    except (Hold, zipfile.BadZipFile, OSError) as exc:
        print(json.dumps({"state": "HOLD_UNSUPPORTED_OR_UNSAFE", "reason": str(exc)[:120]}))
        raise SystemExit(2)


if __name__ == "__main__":
    main()
