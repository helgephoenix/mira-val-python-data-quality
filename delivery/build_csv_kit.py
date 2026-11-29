#!/usr/bin/env python3
"""Deterministic offline Mira Val CSV quality kit release + strict content audit.

This tool never downloads dependencies, executes source files, or reads credentials.
Only an explicit synthetic-data/source-code allowlist can enter the portable ZIP.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys
import tempfile
import zipfile

VERSION = "0.1.0"
ROOT_NAME = f"MiraVal-CSV-Quality-Kit-{VERSION}"
MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_TOTAL_BYTES = 20 * 1024 * 1024
STAMP = (2020, 1, 1, 0, 0, 0)
FILES = (
    "LICENSE",
    "csv_contract/README.md",
    "csv_contract/INTEGRATION.md",
    "csv_contract/csv_contract.py",
    "csv_contract/test_csv_contract.py",
    "csv_contract/test_cli.py",
    "csv_deduplication/csv_dedupe.py",
    "csv_deduplication/test_csv_dedupe.py",
    "csv_deduplication/synthetic_product_catalog.csv",
    "crm_contacts/consolidate_contacts.py",
    "crm_contacts/test_consolidate_contacts.py",
    "crm_contacts/source_A_synthetic.csv",
    "crm_contacts/source_B_synthetic.csv",
    "delivery/README_DELIVERY.md",
    "delivery/build_csv_kit.py",
    "delivery/test_build_csv_kit.py",
)


class KitError(ValueError):
    """Unsafe or mismatching source content/package."""


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_json(data: object) -> bytes:
    return (json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")


def source_bytes(root: Path) -> dict[str, bytes]:
    root = root.resolve(strict=True)
    items = {}
    total = 0
    for name in FILES:
        rel = PurePosixPath(name)
        if rel.is_absolute() or ".." in rel.parts:
            raise KitError("Unsafe source file name")
        path = root.joinpath(*rel.parts)
        if path.is_symlink() or not path.is_file():
            raise KitError(f"Missing/nonregular source: {name}")
        if not path.resolve().is_relative_to(root):
            raise KitError(f"Source path escaped root: {name}")
        if path.stat().st_size > MAX_FILE_BYTES:
            raise KitError(f"Source too large: {name}")
        content = path.read_bytes()
        total += len(content)
        if total > MAX_TOTAL_BYTES:
            raise KitError("Source exceeds safe size limit")
        items[name] = content
    return items


def manifest_for(content: dict[str, bytes]) -> dict:
    # A source-tree fingerprint is invariant across operating systems and clocks.
    entries = [
        {"path": name, "bytes": len(content[name]), "sha256": digest(content[name])}
        for name in FILES
    ]
    return {
        "schema": "mira.csv-quality-kit.manifest.v1",
        "product": ROOT_NAME,
        "version": VERSION,
        "privacy": "offline_only",
        "fixtureData": "synthetic",
        "runtimeDependencies": [],
        "files": entries,
    }


def zipinfo(name: str) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(f"{ROOT_NAME}/{name}", date_time=STAMP)
    info.create_system = 3
    info.external_attr = (stat.S_IFREG | 0o644) << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    return info


def build(root: Path, output: Path) -> dict:
    root = root.resolve(strict=True)
    output = output.resolve()
    content = source_bytes(root)
    if output in {root.joinpath(*PurePosixPath(x).parts).resolve() for x in FILES}:
        raise KitError("Output path would overwrite a source")
    manifest = manifest_for(content)
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, tempname = tempfile.mkstemp(prefix=".mira-csv-kit-", suffix=".zip.tmp", dir=output.parent)
    os.close(fd)
    temp = Path(tempname)
    try:
        with zipfile.ZipFile(temp, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9,
                             allowZip64=False) as archive:
            for name in FILES:
                archive.writestr(zipinfo(name), content[name], compress_type=zipfile.ZIP_DEFLATED,
                                 compresslevel=9)
            archive.writestr(zipinfo("MANIFEST.json"), canonical_json(manifest),
                             compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        verified = verify(temp)
        if not verified["valid"]:
            raise KitError("Built archive failed independent internal verification")
        os.replace(temp, output)
    finally:
        temp.unlink(missing_ok=True)
    return {"status": "PASS_OFFLINE_KIT", "archive": str(output),
            "archive_sha256": digest(output.read_bytes()),
            "fileCount": len(FILES), "sourceManifestSha256": digest(canonical_json(manifest)),
            "totalBytes": output.stat().st_size}


def verify(archive_path: Path) -> dict:
    archive_path = archive_path.resolve(strict=True)
    with zipfile.ZipFile(archive_path, "r", allowZip64=False) as z:
        files = z.infolist()
        expected = [f"{ROOT_NAME}/{name}" for name in FILES] + [f"{ROOT_NAME}/MANIFEST.json"]
        actual = [x.filename for x in files]
        if len(actual) != len(expected) or len(actual) != len(set(actual)) or set(actual) != set(expected):
            raise KitError("Archive has missing, additional or duplicate members")
        for entry in files:
            name = PurePosixPath(entry.filename)
            if name.is_absolute() or ".." in name.parts or entry.is_dir():
                raise KitError("Invalid member path")
            if entry.file_size > MAX_FILE_BYTES:
                raise KitError("Member exceeds safe size")
            if entry.date_time != STAMP:
                raise KitError("Unexpected archive timestamp")
            if entry.external_attr >> 16 != stat.S_IFREG | 0o644:
                raise KitError("Invalid archive member permissions/type")
        if sum(x.file_size for x in files) > MAX_TOTAL_BYTES:
            raise KitError("Archive exceeds safe uncompressed size")
        if z.testzip() is not None:
            raise KitError("CRC validation failed")
        metadata = json.loads(z.read(f"{ROOT_NAME}/MANIFEST.json"))
        if metadata.get("schema") != "mira.csv-quality-kit.manifest.v1" or metadata.get("product") != ROOT_NAME:
            raise KitError("Invalid manifest identity")
        if [item["path"] for item in metadata.get("files", [])] != list(FILES):
            raise KitError("Manifest file order or source list changed")
        for item in metadata["files"]:
            name = item["path"]
            content = z.read(f"{ROOT_NAME}/{name}")
            if item["bytes"] != len(content) or item["sha256"] != digest(content):
                raise KitError(f"File digest mismatch: {name}")
        return {"valid": True, "archive_sha256": digest(archive_path.read_bytes()),
                "fileCount": len(FILES), "sourceManifestSha256": digest(canonical_json(metadata))}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path, help="Build stable ZIP at this path")
    group.add_argument("--verify", type=Path, help="Verify existing ZIP without extraction")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    try:
        result = build(args.root, args.out) if args.out else verify(args.verify)
    except (KitError, ValueError, OSError, zipfile.BadZipFile, KeyError, TypeError) as exc:
        print(json.dumps({"status": "HOLD", "reason": type(exc).__name__}), file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
