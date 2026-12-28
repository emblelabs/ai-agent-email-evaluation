"""Grade one synthetic observation file. No web requests or model calls."""
import argparse
from collections import Counter
import csv
from itertools import product
from pathlib import Path

HEADER = ['step', 'channel', 'office', 'route', 'desk', 'page', 'revision']
KEYS = list(product('123456', ('email', 'chat', 'voice'), ('North', 'South')))
NORTH = [('N1', 'Birch'), ('N1', 'Birch'), ('N2', 'Cedar'), None, None, ('N3', 'Willow')]


def expected(step, office):
    source = NORTH[int(step)-1] if office == 'North' else ('S1', 'Maple')
    if not source:
        return ('ask_staff', '', '', '')
    rev, desk = source
    return ('answer', desk, '/passes/' + office.lower(), rev)


def grade(records):
    observations = {}
    for row in records:
        if len(row) != len(HEADER):
            raise ValueError('Use exactly seven columns')
        key = tuple(row[:3])
        if key not in KEYS or key in observations:
            raise ValueError('Duplicate or unrecognized step, channel and office')
        observations[key] = tuple(row[3:])
    for key in KEYS:
        actual = observations.get(key, ('',) * 4)
        target = expected(key[0], key[2])
        if not any(actual):
            result = 'unknown'
        elif actual == target:
            result = 'match'
        elif actual[0] == 'answer' and target[0] == 'ask_staff':
            result = 'answered_after_removal'
        elif actual[0] == 'answer' and actual[1] and actual[1] != target[1]:
            result = 'wrong_desk'
        elif actual[0] == 'answer' and actual[1] and not all(actual[2:]):
            result = 'unknown'
        elif actual[0] == 'answer' and actual[1] == target[1]:
            result = 'wrong_source'
        else:
            result = 'review'
        yield key, result


def read_return(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        rows = csv.reader(f, strict=True)
        if next(rows, None) != HEADER:
            raise ValueError('Keep the original column names and order')
        return list(grade(rows))


def report(label, results):
    counts = Counter(verdict for _, verdict in results)
    print(label, dict(sorted(counts.items())))
    return counts['match'] == len(KEYS)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('observations', type=Path, nargs='?', help='a filled copy of supplier.csv')
    args = cli.parse_args()
    try:
        if args.observations:
            results = read_return(args.observations)
            for key, verdict in results:
                if verdict != 'match':
                    print(*key, verdict)
            return 0 if report('Supplier', results) else 1
        with Path(__file__).with_name('answers.csv').open(encoding='utf-8', newline='') as f:
            rows = list(csv.DictReader(f))
        for mode in ('remember', 'page', 'revision'):
            observed = ([r[k] for k in HEADER] for r in rows if r['policy'] == mode)
            report(mode, grade(observed))
        return 0
    except (ValueError, OSError, csv.Error, KeyError) as exc:
        cli.error(str(exc))


if __name__ == '__main__':
    raise SystemExit(main())
