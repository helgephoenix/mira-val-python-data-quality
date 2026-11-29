"""Independent deterministic, fail-closed ZIP delivery tests. No external APIs."""
from pathlib import Path
import json
import tempfile
import unittest
import warnings
import zipfile

from build_csv_kit import FILES, ROOT_NAME, KitError, build, verify, zipinfo


class TestOfflineDelivery(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="mira-kit-test-")
        self.root = Path(self.tmp.name) / "fixture"
        self.root.mkdir()
        for name in FILES:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(("test fixture for " + name + "\n").encode("utf-8"))
        self.archive = Path(self.tmp.name) / "bundle.zip"

    def tearDown(self):
        self.tmp.cleanup()

    def test_build_and_verify_full_allowlist(self):
        result = build(self.root, self.archive)
        validated = verify(self.archive)
        self.assertEqual(result["status"], "PASS_OFFLINE_KIT")
        self.assertTrue(validated["valid"])
        self.assertEqual(validated["fileCount"], len(FILES))
        self.assertEqual(result["archive_sha256"], validated["archive_sha256"])

    def test_bytes_reproducible_same_inputs(self):
        first = build(self.root, self.archive)
        second = build(self.root, Path(self.tmp.name) / "second.zip")
        self.assertEqual(first["archive_sha256"], second["archive_sha256"])

    def test_allowlist_excludes_sensitive_extra_files(self):
        (self.root / ".env").write_text("SECRET=never-package")
        (self.root / "leads.db").write_bytes(b"not-a-customer-file")
        build(self.root, self.archive)
        with zipfile.ZipFile(self.archive) as z:
            names = z.namelist()
        self.assertNotIn(f"{ROOT_NAME}/.env", names)
        self.assertNotIn(f"{ROOT_NAME}/leads.db", names)

    def test_rejects_missing_source(self):
        (self.root / FILES[0]).unlink()
        with self.assertRaises(KitError):
            build(self.root, self.archive)
        self.assertFalse(self.archive.exists())

    def test_rejects_oversized_source(self):
        (self.root / FILES[0]).write_bytes(b"x" * (5 * 1024 * 1024 + 1))
        with self.assertRaises(KitError):
            build(self.root, self.archive)
        self.assertFalse(self.archive.exists())

    def test_rejects_overwrite_of_approved_source(self):
        original = (self.root / FILES[0]).read_bytes()
        with self.assertRaises(KitError):
            build(self.root, self.root / FILES[0])
        self.assertEqual((self.root / FILES[0]).read_bytes(), original)

    def test_rejects_modified_archive_member(self):
        build(self.root, self.archive)
        with zipfile.ZipFile(self.archive) as z:
            contents = {name: z.read(name) for name in z.namelist()}
        contents[f"{ROOT_NAME}/{FILES[0]}"] = b"tampered source"
        with zipfile.ZipFile(self.archive, "w") as z:
            for name, data in contents.items():
                z.writestr(zipinfo(name.removeprefix(ROOT_NAME + "/")), data)
        with self.assertRaises(KitError):
            verify(self.archive)

    def test_rejects_extra_zip_member(self):
        build(self.root, self.archive)
        with zipfile.ZipFile(self.archive, "a") as z:
            z.writestr(zipinfo("../unauthorized.txt"), b"escape")
        with self.assertRaises(KitError):
            verify(self.archive)

    def test_rejects_duplicate_zip_member(self):
        build(self.root, self.archive)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            with zipfile.ZipFile(self.archive, "a") as z:
                z.writestr(zipinfo(FILES[0]), b"wrong")
        with self.assertRaises(KitError):
            verify(self.archive)

    def test_rejects_wrong_member_timestamp(self):
        build(self.root, self.archive)
        with zipfile.ZipFile(self.archive) as z:
            contents = [(x.filename, z.read(x.filename)) for x in z.infolist()]
        with zipfile.ZipFile(self.archive, "w") as z:
            for name, payload in contents:
                info = zipinfo(name.removeprefix(ROOT_NAME + "/"))
                if name.endswith("/LICENSE"):
                    info.date_time = (2024, 1, 1, 0, 0, 0)
                z.writestr(info, payload)
        with self.assertRaises(KitError):
            verify(self.archive)

    def test_manifest_has_only_synthetic_and_source(self):
        build(self.root, self.archive)
        with zipfile.ZipFile(self.archive) as z:
            manifest = json.loads(z.read(f"{ROOT_NAME}/MANIFEST.json"))
        self.assertEqual([r["path"] for r in manifest["files"]], list(FILES))
        self.assertEqual(manifest["runtimeDependencies"], [])
        self.assertEqual(manifest["privacy"], "offline_only")

    def test_missing_package_is_reported(self):
        with self.assertRaises(FileNotFoundError):
            verify(self.archive)


if __name__ == "__main__":
    unittest.main()
