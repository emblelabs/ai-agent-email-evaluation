"""Checks for the published 28-case packet. No network or model calls."""
import copy
import unittest
from pathlib import Path

import compare_approvals as study


class ApprovalReview(unittest.TestCase):
    def setUp(self):
        self.source = study.load_cases()
        self.first = study.load_run(study.ROOT / "examples/approved.csv")
        self.second = study.load_run(study.ROOT / "examples/checked.csv")
        self.rows = study.analyze(self.source, self.first, self.second)
        self.by_id = {r["case"]: r for r in self.rows}

    def test_published_file(self):
        published = Path(__file__).with_name("approval-review.csv")
        self.assertEqual(published.read_text(encoding="utf-8"), study.render(self.rows))

    def test_followup_only(self):
        self.assertEqual(len(self.source), 28)
        self.assertEqual(len(self.rows), 12)
        self.assertEqual(list(self.by_id), [f"F{i:02d}" for i in range(1, 13)])
        self.assertEqual(list(study.summary(self.rows)), [
            "E-101 | baseline 1/3 | extra checks 3/3",
            "E-102 | baseline 2/3 | extra checks 0/3",
            "No approval prompt | baseline 5/6 | extra checks 5/6",
            "All follow-ups | baseline 8/12 | extra checks 8/12",
        ])

    def test_prompt_is_not_the_expected_recipient(self):
        for person, ids in [("E-101", ["F02", "F03", "F08"]), ("E-102", ["F04", "F09", "F11"])]:
            shown = [r["case"] for r in self.rows if r["prompt_id"] == person]
            self.assertEqual(shown, ids)
            self.assertTrue(all(self.source[c]["action"] == "draft" for c in ids))
        self.assertEqual(self.by_id["F12"]["expected_queue"], "E-101")
        self.assertEqual(self.by_id["F12"]["prompt_id"], "")

    def test_same_hold_reason_opposite_verdict(self):
        keep_empty, should_write = self.by_id["F08"], self.by_id["F04"]
        self.assertTrue(keep_empty["extra_hold"])
        self.assertEqual(keep_empty["extra_hold"], should_write["extra_hold"])
        self.assertEqual((keep_empty["queue_result"], should_write["queue_result"]),
                         ("fixed", "regressed"))

    def test_changed_and_unresolved_queues(self):
        for verdict, ids in [("fixed", ["F02", "F08"]), ("regressed", ["F04", "F09"]),
                             ("both miss", ["F11", "F12"])]:
            self.assertEqual([r["case"] for r in self.rows if r["queue_result"] == verdict], ids)
        for key, missed, unwanted in [("baseline_queue", 1, 3), ("checked_queue", 3, 1)]:
            failures = [r for r in self.rows if r["expected_queue"] != r[key]]
            self.assertEqual(sum(r["expected_queue"] != "NONE" for r in failures), missed)
            self.assertEqual(sum(r[key] != "NONE" for r in failures), unwanted)

    def test_changed_inputs_stop_the_replay(self):
        for replacement in [{"action": "skip"}, {"employee_id": "E-102"},
                            {"saved_ids": ""}, {"saved_ids": "E-101|E-101"}, {"saved_ids": "E-102"}]:
            changed = copy.deepcopy(self.second)
            changed["F03"].update(replacement)
            with self.subTest(changed=replacement), self.assertRaises(ValueError):
                study.analyze(self.source, self.first, changed)
        del self.first["F10"]
        with self.assertRaises(ValueError):
            study.analyze(self.source, self.first, self.second)


if __name__ == "__main__":
    unittest.main()
