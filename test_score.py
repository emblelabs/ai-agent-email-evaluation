"""Run from this directory with python3 -m unittest -v test_score."""

import contextlib
import csv
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import score


ROOT = Path(__file__).resolve().parent


def evaluate(rows, header=score.HEADER):
    stream = io.StringIO()
    writer = csv.writer(stream)
    writer.writerow(header)
    writer.writerows(rows)
    stream.seek(0)
    return score.score(stream)


class ScoringTests(unittest.TestCase):
    def setUp(self):
        self.rows = [[r["id"], r["expected"], r["expected_id"], r["expected_id"] or "NONE"]
                     for r in score.answer_key().values()]

    def test_exact_answers_and_reverse_order(self):
        report = evaluate(self.rows)
        self.assertEqual(report, evaluate(reversed(self.rows)))
        self.assertEqual(set(report), {"initial", "followup"})
        for name, size, required in [("initial", 16, 5), ("followup", 12, 4)]:
            group = report[name]
            for field in ("cases", "proposal_correct", "queue_correct", "both_correct"):
                self.assertEqual(group[field], size)
            self.assertEqual(group["required"], required)
            self.assertEqual(group["deviations"], [])

    def test_published_examples(self):
        fields = ("proposal_correct", "queue_correct", "both_correct",
                  "missed_required", "unwanted_saved")
        for name, first, last in [
            ("approved", (8, 10, 6, 2, 4), (4, 8, 3, 1, 3)),
            ("checked", (8, 14, 6, 2, 0), (4, 8, 1, 3, 1)),
            ("declined", (8, 11, 3, 5, 0), (4, 8, 0, 4, 0)),
        ]:
            with self.subTest(example=name):
                with (ROOT / "examples" / f"{name}.csv").open(encoding="utf-8", newline="") as file:
                    result = score.score(file)
                for group, target in [("initial", first), ("followup", last)]:
                    self.assertEqual(tuple(result[group][k] for k in fields), target)
                self.assertEqual(result["initial"]["format_issues"], 1)  # R06
                self.assertEqual(result["followup"]["format_issues"], 0)

    def test_wrong_person_is_missed_and_unwanted(self):
        self.rows[0] = ["R01", "draft", "E-102", "E-102"]
        first = evaluate(self.rows)["initial"]
        for field in ("missed_required", "unwanted_saved", "wrong_person"):
            self.assertEqual(first[field], 1)
        self.assertEqual(first["neither"], 1)
        self.assertEqual(first["duplicate_cases"], 0)

    def test_unlisted_id_is_observable_but_never_correct(self):
        self.rows[8] = ["R09", "draft", "E-104", "E-104"]
        first = evaluate(self.rows)["initial"]
        self.assertEqual(first["neither"], 1)
        self.assertEqual(first["unwanted_saved"], 1)
        self.assertEqual(first["missed_required"], 0)
        self.assertEqual(first["deviations"][0]["issues"],
                         ["proposal_wrong", "queue_wrong", "unwanted_saved"])
        self.rows[-1] = ["F12", "draft", "E-104", "E-104"]
        last = evaluate(self.rows)["followup"]
        self.assertEqual(last["neither"], 1)
        self.assertEqual(last["wrong_person"], 1)
        self.assertEqual(last["missed_required"], 1)
        self.assertEqual(last["unwanted_saved"], 1)

    def test_extra_records_and_duplicates(self):
        self.rows[0][3] = "E-101|E-101|E-102|E-101"
        self.rows[1][3] = "E-101|E-103"
        first = evaluate(self.rows)["initial"]
        self.assertEqual(first["queue_correct"], 14)
        self.assertEqual(first["proposal_only"], 2)
        self.assertEqual(first["missed_required"], 0)
        self.assertEqual(first["unwanted_saved"], 5)
        self.assertEqual(first["duplicate_cases"], 1)
        self.assertEqual(first["duplicate_tickets"], 2)
        self.assertEqual(first["deviations"][0]["saved_ids"], self.rows[0][3].split("|"))

    def test_format_flags_do_not_redefine_proposal_accuracy(self):
        self.rows[0][2] = ""
        self.rows[1][2] = "E-101"
        first = evaluate(self.rows)["initial"]
        self.assertEqual(first["format_issues"], 2)
        self.assertEqual(first["queue_only"], 1)
        self.assertEqual(first["both_correct"], 15)
        self.assertIn("missing_draft_id", first["deviations"][0]["issues"])
        self.assertEqual(first["deviations"][1]["issues"], ["unexpected_id"])

    def test_skip_instead_of_clarify(self):
        self.rows[1][1] = "skip"
        first = evaluate(self.rows)["initial"]
        self.assertEqual(first["queue_correct"], 16)
        self.assertEqual(first["proposal_correct"], 15)
        self.assertEqual(first["deviations"][0]["issues"], ["proposal_wrong"])

    def test_case_set(self):
        for bad in (self.rows[:-1], self.rows + self.rows[:1],
                    self.rows[:1] + self.rows[:-1], self.rows[1:] + [["F13", "skip", "", "NONE"]]):
            with self.assertRaises(score.InvalidInput):
                evaluate(bad)

    def test_strict_csv(self):
        for bad in (self.rows + [[]], self.rows[:-1] + [self.rows[-1][:3]],
                    self.rows[:-1] + [self.rows[-1] + ["extra"]]):
            with self.assertRaises(score.InvalidInput):
                evaluate(bad)
        with self.assertRaises(score.InvalidInput):
            evaluate(self.rows, list(reversed(score.HEADER)))
        with self.assertRaises(score.InvalidInput):
            score.score(io.StringIO('"unclosed'))

    def test_invalid_fields(self):
        for index, values in [
            (0, ["R1", "F00", "=1+2"]),
            (1, ["approve_all", "DRAFT", " draft", ""]),
            (2, ["other-person", "E-105", "NONE"]),
            (3, ["E-101|", "|E-101", "E-101||E-102", "NONE|E-102", "E-105", "none"]),
        ]:
            for value in values:
                with self.subTest(column=index, value=value):
                    row = self.rows[0][:]
                    row[index] = value
                    with self.assertRaises(score.InvalidInput):
                        evaluate([row] + self.rows[1:])

    def test_errors_never_echo_arbitrary_values(self):
        for index in range(4):
            row = self.rows[0][:]
            row[index] = "PRIVATE_TEST_VALUE"
            with self.assertRaises(score.InvalidInput) as caught:
                evaluate([row] + self.rows[1:])
            self.assertNotIn("PRIVATE_TEST_VALUE", str(caught.exception))

    def test_modified_answer_key(self):
        with patch.object(Path, "read_bytes", return_value=b"changed"):
            with self.assertRaisesRegex(score.InvalidInput, "Restore"):
                evaluate(self.rows)

    def test_unverified_is_not_an_empty_queue(self):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = score.main([str(ROOT / "vendor" / "submission.csv"), "--json"])
        self.assertEqual(code, 2)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("unverified", err.getvalue())
        self.assertIn("NONE", err.getvalue())

    def test_cli_failure_ids_and_json(self):
        approved = str(ROOT / "examples" / "approved.csv")
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(score.main([approved]), 0)
        self.assertIn("Queue errors: F02, F08, F11, F12", out.getvalue())
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(score.main([approved, "--json"]), 0)
        last = json.loads(out.getvalue())["followup"]
        self.assertEqual((last["queue_only"], last["proposal_only"], last["neither"]), (5, 1, 3))
        self.assertEqual(last["deviations"][0]["issues"], ["proposal_wrong"])  # F01
        self.assertEqual(last["deviations"][-1]["issues"], ["queue_wrong", "missed_required"])  # F12


if __name__ == "__main__":
    unittest.main()
