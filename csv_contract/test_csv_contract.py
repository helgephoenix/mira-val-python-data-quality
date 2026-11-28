import io
import unittest
from csv_contract import audit


class ContractTests(unittest.TestCase):
    def check(self, content, required=()):
        return audit(io.StringIO(content), required)

    def test_valid(self):
        self.assertEqual(self.check('id,name\n1,A\n', ['id']),
                         {'valid': True, 'rows_read': 1, 'issues': {}})

    def test_empty(self):
        self.assertEqual(self.check('')['issues'], {'missing_header': 1})

    def test_duplicate_header(self):
        self.assertEqual(self.check('id,id\n1,2\n')['issues'], {'duplicate_header': 1})

    def test_empty_header(self):
        self.assertEqual(self.check('id, \n1,2\n')['issues'], {'empty_header': 1})

    def test_missing_column(self):
        self.assertEqual(self.check('id\n1\n', ['name'])['issues'], {'missing_required_column': 1})

    def test_blank_required(self):
        self.assertEqual(self.check('id,name\n ,A\n', ['id'])['issues'], {'missing_required_value': 1})

    def test_ragged(self):
        self.assertEqual(self.check('id,name\n1\n2,A,B\n')['issues'], {'row_width_mismatch': 2})

    def test_multiline(self):
        self.assertTrue(self.check('id,name\n1,"A\nB"\n', ['name'])['valid'])

    def test_bad_quotes(self):
        self.assertEqual(self.check('id\n"unterminated')['issues'], {'invalid_csv_or_encoding': 1})

    def test_wide_required_schema(self):
        names = [f'col{i}' for i in range(4096)]
        content = ','.join(names) + '\n' + ','.join(['x'] * len(names)) + '\n'
        self.assertTrue(self.check(content, reversed(names))['valid'])

    def test_duplicate_required_header_and_missing_value(self):
        report = self.check('id,id,email\n,,\n', ['id', 'email', 'absent'])
        self.assertEqual(report['issues'], {'duplicate_header': 1,
                         'missing_required_column': 1, 'missing_required_value': 1})

    def test_no_data_in_report(self):
        self.assertNotIn('SECRET', repr(self.check('id\nSECRET,extra\n')))


if __name__ == '__main__':
    unittest.main()
