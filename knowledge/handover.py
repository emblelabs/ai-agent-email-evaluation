"""Check the offline pass desk demo and optionally rebuild its ZIP."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
from pathlib import Path
import sqlite3
import sys
import unittest
from zipfile import ZipFile, ZipInfo


HERE = Path(__file__).resolve().parent
FILES = (
    'HANDOVER.md', 'README.md', 'answers.csv', 'changes.csv', 'handover.py',
    'questions.csv', 'replay.py', 'score.py', 'supplier.csv', 'supplier.md',
    'test_knowledge.py',
)
MATCHES = {'remember': 24, 'page': 33, 'revision': 36}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked_files():
    contents = {name: (HERE / name).read_bytes() for name in FILES}
    manifest = (HERE / 'SHA256SUMS').read_bytes()
    expected = ''.join(f'{sha256(data).hexdigest()}  {name}\n'
                       for name, data in contents.items()).encode('ascii')
    if manifest != expected:
        changed = [line.split('  ')[1] for line in expected.decode().splitlines()
                   if line.encode() not in manifest.splitlines()]
        raise ValueError('Checksum mismatch. Check ' + (', '.join(changed) or 'SHA256SUMS'))
    print(f'Checksums match for {len(contents)} files.')
    return {**contents, 'SHA256SUMS': manifest}


def verify(answers):
    # Check the package before importing the experiment.
    import replay
    import score
    import test_knowledge

    require(replay.export() == answers, 'Replay differs from answers.csv.')
    rows = list(csv.DictReader(answers.decode('utf-8').splitlines()))
    require(len(rows) == 108, 'Expected 108 decisions.')
    print(f'108 decisions match answers.csv with SQLite {sqlite3.sqlite_version}.')
    for rule, expected in MATCHES.items():
        records = [[row[key] for key in score.HEADER] for row in rows if row['policy'] == rule]
        results = Counter(verdict for _, verdict in score.grade(records))
        require(len(records) == results.total() == 36 and results['match'] == expected,
                f'{rule} expected {expected}/36 matches, got {dict(results)}.')
        print(f'{rule} {results["match"]}/36')

    suite = unittest.defaultTestLoader.loadTestsFromTestCase(test_knowledge.Check)
    require(any(test.id().endswith('.test_version_reuse_hazard') for test in suite),
            'Missing revision reuse test.')
    result = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(suite)
    require(result.wasSuccessful() and result.testsRun == 9 and not result.skipped,
            'Expected nine passing tests with no skips.')
    print('9 tests passed. Reusing N1 reproduced stale Birch while a fresh lookup found Cedar.')


def build(contents):
    path = HERE / 'pass-desk-handover.zip'
    # Stored entries, fixed order and fixed metadata keep rebuilds byte-identical.
    with ZipFile(path, 'w') as archive:
        for name, data in contents.items():
            entry = ZipInfo(name, (2026, 12, 28, 0, 0, 0))
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, data)
    print(f'{sha256(path.read_bytes()).hexdigest()}  {path.name}')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--build', action='store_true', help='write pass-desk-handover.zip after verification')
    args = cli.parse_args()
    try:
        files = checked_files()
        verify(files['answers.csv'])
        if args.build:
            build(files)
    except (OSError, ValueError, KeyError, csv.Error, sqlite3.Error) as exc:
        cli.exit(1, f'Check failed. {exc}\n')
