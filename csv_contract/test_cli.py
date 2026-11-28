import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from csv_contract import main


class CLITests(unittest.TestCase):
    def run_cli(self, data, *args):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.csv"
            if data is not None:
                path.write_bytes(data)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = main([str(path), *args])
            if data is not None:
                self.assertEqual(path.read_bytes(), data)
            return code, json.loads(out.getvalue())

    def test_valid_utf8_bom(self):
        code, report = self.run_cli(b'\xef\xbb\xbfid,name\r\n1,A\r\n', '--required', 'id')
        self.assertEqual(code, 0)
        self.assertEqual(report, {'valid': True, 'rows_read': 1, 'issues': {}})

    def test_invalid_required_value(self):
        code, report = self.run_cli(b'id,email\n1,\n', '--required', 'email')
        self.assertEqual(code, 1)
        self.assertEqual(report['issues'], {'missing_required_value': 1})

    def test_missing_file(self):
        code, report = self.run_cli(None)
        self.assertEqual(code, 2)
        self.assertEqual(report['issues'], {'input_unavailable': 1})

    def test_bad_encoding(self):
        code, report = self.run_cli(b'id\n\xff\n')
        self.assertEqual(code, 1)
        self.assertEqual(report['issues'], {'invalid_csv_or_encoding': 1})

    def test_no_sensitive_values_in_report(self):
        code, report = self.run_cli(b'id\nprivate@example.org,extra\n')
        self.assertEqual(code, 1)
        self.assertNotIn('private@example.org', json.dumps(report))

    def test_repeated_required_argument(self):
        code, report = self.run_cli(b'id\n1\n', '--required', 'email', '--required', 'email')
        self.assertEqual(code, 1)
        self.assertEqual(report['issues'], {'missing_required_column': 1})


if __name__ == '__main__':
    unittest.main()
