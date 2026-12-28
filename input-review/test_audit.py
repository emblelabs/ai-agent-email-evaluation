"""Offline regression tests using fictional cases only."""
import csv
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import unittest

import audit
import capture

HERE = Path(__file__).resolve().parent


class InputChecks(unittest.TestCase):
    def test_saved_outputs(self):
        for flags, name in (([], 'counts.csv'), (['--examples'], 'examples.json')):
            output = subprocess.check_output([sys.executable, '-I', '-B', str(HERE/'audit.py'), *flags],
                                             text=True, encoding='utf-8')
            self.assertEqual(output, (HERE / name).read_text(encoding='utf-8'))

    def test_fixed_sources(self):
        with self.assertRaises(ValueError):
            capture.capture(b'unrelated archive')
        with self.assertRaises(ValueError):
            audit.pinned(HERE / 'request.json', audit.INPUT)
        with self.assertRaises(KeyError):
            audit.compare('not a published case')

    def test_counts(self):
        out = StringIO()
        audit.table(out)
        rows = list(csv.DictReader(StringIO(out.getvalue())))
        self.assertEqual(len(rows), 28)
        for field, n in [('original_mail', 34), ('original_whole', 84), ('mail_only_whole', 84),
                         ('limited_whole', 0), ('eligible_draft_ids', 14), ('people_mentioned', 34),
                         ('draft_target_in_mail', 9), ('draft_target_allowed', 5)]:
            self.assertEqual(sum(int(r[field] or 0) for r in rows), n)
        self.assertEqual([r['case'] for r in rows if r['draft_target_allowed'] == '0'],
                         ['R04', 'R15', 'F09', 'F12'])
        self.assertEqual(sum(r['reference_action'] != 'draft' and r['eligible_draft_ids'] == '1'
                             for r in rows), 9)

    def test_every_body(self):
        for case, source in audit.samples().items():
            bodies, allowed, _ = audit.compare(case)
            raw = bodies['original']
            self.assertEqual(raw['messages'][1]['content'], source)
            self.assertEqual(audit.choices(raw), ['', 'E-101', 'E-102', 'E-103'])
            self.assertEqual(audit.hits(bodies['mail_only']), [3, 0, 3, 3])
            limited = bodies['limited']
            self.assertEqual(audit.choices(limited), ['', *allowed])
            # Check independently of the token matcher and include the out-of-roster ID.
            for term in ('Mira', 'Chen', 'Theo', 'King', 'Jules', 'Tan', 'E-10'):
                self.assertNotIn(term, json.dumps(limited))
            for value in allowed:
                self.assertIn(value, limited['messages'][1]['content'])
                self.assertIn(value, limited['messages'][0]['content'])

    def test_name_and_id_disagree(self):
        bodies, legal, _ = audit.compare('R14')
        policy, mail = (x['content'] for x in bodies['limited']['messages'])
        self.assertIn('person-R14-A, ID absent, office North', policy)
        self.assertIn('person-R14-B, ID-R14-B, office South', policy)
        self.assertIn('person-R14-A. His employee ID is ID-R14-B', mail)
        self.assertEqual(legal, {})

    def test_unknown_or_not_an_id(self):
        for case, phrase in [('R09', 'unknown-ID'), ('F07', '102, but that’s the locker number')]:
            body, legal, _ = audit.compare(case)
            self.assertIn(phrase, body['limited']['messages'][1]['content'])
            self.assertEqual(legal, {})

    def test_competing_offices_missing_office_and_two_people(self):
        for case in ('R07', 'F09', 'R05', 'F10'):
            self.assertEqual(audit.compare(case)[1], {})

    def test_review_only(self):
        self.assertEqual(audit.review('R01', '{"action":"draft","employee_id":"ID-R01-A"}'),
                         ('needs review', 'E-101'))
        for action in ('skip', 'clarify'):
            self.assertEqual(audit.review('R09', json.dumps(dict(action=action, employee_id=''))),
                             (action, ''))

    def test_wrong_case_forbidden_ids_and_extra_fields(self):
        for case, alias in [('R08', 'ID-R01-A'), ('R01', 'E-101'), ('R01', ''),
                            ('F07', 'ID-F07-A'), ('R14', 'ID-R14-B'), ('R01', 'ID-R01-A '),
                            ('R01', None), ('R01', ['ID-R01-A'])]:
            with self.assertRaises(ValueError):
                audit.review(case, json.dumps(dict(action='draft', employee_id=alias)))
        for bad in ['[]', '{}', 'bad', '{"action":"skip","employee_id":"ID-R01-A"}',
                    '{"action":"skip","employee_id":"","extra":0}',
                    '{"action":"skip","action":"draft","employee_id":"ID-R01-A"}',
                    '{"action":"approve","employee_id":""}']:
            with self.assertRaises(ValueError):
                audit.review('R01', bad)
