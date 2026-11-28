"""Offline CSV structure and required-field validation; reports never include cell values."""
import argparse
import csv
import json
from collections import Counter


def audit(stream, required=()):
    required = tuple(dict.fromkeys(required))
    issues = Counter()
    rows = 0
    try:
        reader = csv.reader(stream, strict=True)
        header = next(reader, None)
        if not header:
            issues['missing_header'] += 1
        else:
            issues['empty_header'] += sum(not name.strip() for name in header)
            header_counts = Counter(header)
            issues['duplicate_header'] += len(header) - len(header_counts)
            missing = set(required) - header_counts.keys()
            issues['missing_required_column'] += len(missing)
            required_set = set(required)
            positions = [i for i, name in enumerate(header)
                         if name in required_set and header_counts[name] == 1]
            for row in reader:
                rows += 1
                if len(row) != len(header):
                    issues['row_width_mismatch'] += 1
                    continue
                if any(not row[i].strip() for i in positions):
                    issues['missing_required_value'] += 1
    except (csv.Error, UnicodeError):
        issues['invalid_csv_or_encoding'] += 1
    result = {key: count for key, count in sorted(issues.items()) if count}
    return {'valid': not result, 'rows_read': rows, 'issues': result}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file')
    parser.add_argument('--required', action='append', default=[])
    args = parser.parse_args(argv)
    try:
        with open(args.file, encoding='utf-8-sig', newline='') as stream:
            report = audit(stream, args.required)
    except OSError:
        print(json.dumps({'valid': False, 'rows_read': 0, 'issues': {'input_unavailable': 1}}))
        return 2
    print(json.dumps(report, sort_keys=True))
    return 0 if report['valid'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
