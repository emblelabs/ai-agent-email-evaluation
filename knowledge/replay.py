"""Replay fictional pass-desk lookups in SQLite. No external services."""
import argparse
import csv
import io
from pathlib import Path
import re
import sqlite3

HERE = Path(__file__).resolve().parent
POLICIES = ('remember', 'page', 'revision')
FIELDS = ['policy', 'step', 'channel', 'office', 'cache_hit', 'route', 'desk', 'page', 'revision']
REVIEW = ('ask_staff', '', '', '')


def inputs(name):
    with (HERE / name).open(encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def change(db, event):
    office, rev, desk = (event[k] for k in ['office', 'revision', 'desk'])
    page = '/passes/' + office.lower()
    current = db.execute('SELECT rev FROM pages WHERE page=?', (page,)).fetchone()
    if event['action'] == 'draft':
        db.execute('INSERT INTO drafts VALUES (?,?,?)', (page, rev, desk))
        return
    if event['action'] == 'withdraw':
        if current != (rev,):
            raise ValueError('Unexpected withdrawal')
        db.execute('DELETE FROM pages WHERE page=?', (page,))
        return
    if event['action'] != 'publish' or not desk:
        raise ValueError('Check the publication event')
    draft = db.execute('SELECT desk FROM drafts WHERE page=? AND rev=?', (page, rev)).fetchone()
    if draft and draft != (desk,):
        raise ValueError('Draft and approved desk differ')
    db.execute('DELETE FROM drafts WHERE page=? AND rev=?', (page, rev))
    db.execute('DELETE FROM pages WHERE page=?', (page,))
    db.execute('INSERT INTO pages VALUES (?,?,?,?)',
               (page, rev, desk, f'Collect your {office} building pass at the {desk} desk.'))


def retrieve(db, question):
    # Two offices. Avoid guessing if the request omits one or names both.
    words = set(re.findall('[a-z]+', question.lower()))
    offices = words.intersection({'south', 'north'})
    if len(offices) != 1 or 'pass' not in words:
        return REVIEW
    hits = db.execute('SELECT desk,page,rev FROM pages WHERE pages MATCH ? ORDER BY rank',
                      ('pass AND ' + offices.pop(),)).fetchall()
    return ('answer', *hits[0]) if len(hits) == 1 else REVIEW


def lookup(db, cache, q, policy):
    key = (q['channel'], q['question'])
    answer = cache.get(key)
    if answer:
        if policy == 'remember':
            return 'yes', answer
        row = db.execute('SELECT rev FROM pages WHERE page=?', (answer[2],)).fetchone()
        if row and (policy == 'page' or row[0] == answer[3]):
            return 'yes', answer
        del cache[key]
    answer = retrieve(db, q['question'])
    if answer != REVIEW:
        cache[key] = answer
    return 'no', answer


def run(policy):
    if policy not in POLICIES:
        raise ValueError('Unknown policy')
    db = sqlite3.connect(':memory:')
    try:
        db.execute('CREATE VIRTUAL TABLE pages USING fts5(page UNINDEXED, rev UNINDEXED, desk UNINDEXED, passage)')
        db.execute('CREATE TABLE drafts (page, rev, desk, PRIMARY KEY(page,rev))')
        cache = {}
        changes, questions = inputs('changes.csv'), inputs('questions.csv')
        for step in dict.fromkeys(c['step'] for c in changes):
            with db:
                for c in changes:
                    if c['step'] == step:
                        change(db, c)
            for q in questions:
                hit, answer = lookup(db, cache, q, policy)
                yield [policy, step, q['channel'], q['office'], hit, *answer]
    finally:
        db.close()


def export():
    output = io.StringIO(newline='')
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(FIELDS)
    for mode in POLICIES:
        writer.writerows(run(mode))
    return output.getvalue().encode('utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--save', type=Path, help='write to a new CSV instead of checking the published results')
    args = parser.parse_args()
    data = export()
    if args.save:
        with args.save.open('xb') as f:
            f.write(data)
    elif data != (HERE / 'answers.csv').read_bytes():
        parser.exit(1, 'Mismatch. Inspect the inputs, SQLite version and saved answers.\n')
    print(f'{len(data.splitlines())-1} decisions across {len(POLICIES)} policies, SQLite {sqlite3.sqlite_version}.')
