"""Read the saved records only. No Gitea or network needed."""
import unittest
from run import HERE, retry, rows


class SavedReview(unittest.TestCase):
    def setUp(self):
        self.snapshots = rows(HERE / "observed.csv")
        self.cases = {r["id"]: r for r in rows(HERE.parent / "reference/decisions.csv") if r["stage"] == "held"}

    def test_review_inbox(self):
        queue = [r for r in self.snapshots if r["case"] == "all"]
        self.assertEqual(len(queue), 10)
        for row, (case, draft) in zip(queue, self.cases.items(), strict=True):
            self.assertEqual(row["body"], draft["message"])
            self.assertEqual(row["title"], case + " / review " + draft["employee_id"])

    def test_decisions_against_source(self):
        review = {r["id"]: r["decision"] for r in rows(HERE / "review.csv")}
        self.assertEqual(review, {k: r["expected_id"] or r["expected"] for k,r in self.cases.items()})
        self.assertEqual([k for k,x in review.items() if x != "clarify"], ["R04", "R15", "F12"])
        for case, decision in review.items():
            for rule in (("repeat", "subject", "reference", "missing") if case == "F12" else ("review",)):
                records = [r for r in self.snapshots if r["case"] == case and r["rule"] == rule]
                self.assertEqual([r["number"] for r in records if r["stage"] == "before"], [""])
                self.assertEqual([r["body"] for r in records if r["stage"] == "after"],
                                 [""] if decision == "clarify" else [f"Request {case} / recipient {decision}"])

    def test_visible_state_after_retry(self):
        for rule, (action, count) in {"repeat": ("create", 2), "subject": ("create", 2),
                                     "reference": ("keep", 1), "missing": ("escalate", 1)}.items():
            records = [r for r in self.snapshots if r["rule"] == rule]
            before, = [r for r in records if r["stage"] == "after"]
            edited, = [r for r in records if r["stage"] == "edit"]
            self.assertEqual(retry(rule, before, [edited]), action)
            final = [r for r in records if r["stage"] == "retry"]
            self.assertEqual([r["number"] for r in final], [str(n+1) for n in range(count)])
            self.assertTrue(all(r["action"] == action for r in final))
            self.assertEqual(final[0]["body"], edited["body"])
            if count == 2:
                self.assertEqual(final[1]["body"], before["body"])
        item, = [r for r in self.snapshots if r["stage"] == "triage" and r["case"] == "F12"]
        self.assertEqual((item["number"], item["title"]), ("10", "Manual check / F12"))
        self.assertIn("Verify F12 against orders-f12-missing", item["body"])
        self.assertIn(self.cases["F12"]["message"], item["body"])

    def test_no_blind_retry_on_uncertain_reference(self):
        expected = {"body": "Request F12 / recipient E-101"}
        for found in ([], [expected, expected], [{"body": "Request F12 / recipient E-102"}]):
            self.assertEqual(retry("reference", expected, found), "escalate")


if __name__ == "__main__":
    unittest.main()
