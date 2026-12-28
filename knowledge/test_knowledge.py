from collections import Counter
import sqlite3
import unittest

import replay
import score


def rows(mode='revision'):
    return [r[1:4] + r[5:] for r in replay.run(mode)]


def counts(records):
    return Counter(v for _, v in score.grade(records))


class Check(unittest.TestCase):
    def test_recorded_export(self):
        self.assertEqual(replay.export(), (replay.HERE / 'answers.csv').read_bytes())

    def test_full_sets(self):
        self.assertEqual(counts(rows('remember')), {'match': 24, 'wrong_desk': 6, 'answered_after_removal': 6})
        self.assertEqual(counts(rows('page')), {'match': 33, 'wrong_desk': 3})
        self.assertEqual(counts(reversed(rows())), {'match': 36})

    def test_same_link_different_answer(self):
        a, b = rows('page')[12], rows()[12]
        self.assertEqual(a[:4], ['3', 'email', 'North', 'answer'])
        self.assertEqual(a[5], b[5])
        self.assertEqual((a[4], b[4]), ('Birch', 'Cedar'))

    def test_draft_never_sent(self):
        for row in rows():
            if row[2] == 'North' and row[0] == '2':
                self.assertEqual(row[6], 'N1')
            if row[2] == 'North' and row[0] in ('4', '5'):
                self.assertEqual(row[3:], ['ask_staff', '', '', ''])

    def test_stop_on_unresolved_office(self):
        for q in ('Building pass?', 'North or South pass?', 'North desk?'):
            self.assertEqual(replay.retrieve(None, q), replay.REVIEW)

    def test_absent(self):
        self.assertEqual(counts(rows()[1:]), {'unknown': 1, 'match': 35})
        blank = score.read_return(replay.HERE / 'supplier.csv')
        self.assertEqual([v for _, v in blank], ['unknown']*36)

    def test_duplicates_and_typos(self):
        for invalid in (rows() + rows()[:1], [['7', 'chat', 'North'] + [''] * 4], [['1']]):
            with self.assertRaises(ValueError):
                counts(invalid)

    def test_source_lineage(self):
        data = rows()
        data[0][6] = 'draft'
        data[1][5] = ''
        data[2][3:] = ['ask_staff', '', '', '']
        data[3][5] = '/passes/north'
        self.assertEqual(counts(data), {'wrong_source': 2, 'unknown': 1, 'review': 1, 'match': 32})

    def test_version_reuse_hazard(self):
        db = sqlite3.connect(':memory:')
        self.addCleanup(db.close)
        db.execute('CREATE VIRTUAL TABLE pages USING fts5(page UNINDEXED, rev UNINDEXED, desk UNINDEXED, passage)')
        db.execute("INSERT INTO pages VALUES ('/passes/north','N1','Birch','North pass')")
        cache, q = {}, {'channel': 'chat', 'question': 'North pass?'}
        replay.lookup(db, cache, q, 'revision')
        db.execute("UPDATE pages SET desk='Cedar', passage='North pass at Cedar'")
        self.assertEqual(replay.lookup(db, cache, q, 'revision')[1][1], 'Birch')
        self.assertEqual(replay.retrieve(db, q['question'])[1], 'Cedar')


if __name__ == '__main__':
    unittest.main()
