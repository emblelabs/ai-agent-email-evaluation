"""Exercise the release comparison without networks, accounts or credentials."""

import contextlib
import csv
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

import compare_runs as runner
import score

ROOT = Path(__file__).resolve().parent
A, B, C = [ROOT / "examples" / (f + ".csv") for f in ("approved", "checked", "declined")]


class Comparison(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.key = score.answer_key()

    def report(self, first, second, expected, strict=False):
        out, err = StringIO(), StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(runner.main([str(first), str(second), "--junit"] +
                                         (["--strict"] if strict else [])), expected)
        xml = ET.fromstring(out.getvalue())
        self.assertEqual(len(xml), 1 if expected == 2 else 28)
        self.assertEqual(len(xml), len({node.get("name") for node in xml}))
        for elem, attr in [("failure", "failures"), ("skipped", "skipped"), ("error", "errors")]:
            self.assertEqual(int(xml.get(attr)), len(xml.findall("testcase/" + elem)))
        for private in [str(self.folder), "E-101", "E-102", "private-input", "Mira", "Theo"]:
            self.assertNotIn(private, out.getvalue() + err.getvalue())
        return xml

    def test_saved_runs(self):
        for before, after, failures, open_count in (
            (A, B, 2, 20), (B, A, 6, 14), (B, C, 4, 22),
            (C, B, 1, 21), (A, C, 6, 20), (C, A, 7, 13),
        ):
            xml = self.report(before, after, 1)
            self.assertEqual(int(xml.get("failures")), failures)
            self.assertEqual(int(xml.get("skipped")), open_count)
        xml = self.report(A, B, 1)
        self.assertEqual([n.get("name") for n in xml if n.find("failure") is not None], ["F04", "F09"])
        self.assertIn("missed_required", xml.find("testcase[@name='F04']/failure").text)

    def test_retained_issues_are_not_counted_as_clean(self):
        for sample, issues in ((A, 20), (B, 22), (C, 26)):
            self.assertEqual(int(self.report(sample, sample, 0).get("skipped")), issues)
            self.assertEqual(int(self.report(sample, sample, 1, strict=True).get("failures")), issues)

    def test_reordering_and_missing_evidence(self):
        rows = A.read_text().splitlines()
        path = self.folder / "private-input.csv"
        path.write_text("\ufeff" + "\r\n".join(rows[:1] + rows[:0:-1]))
        self.report(A, path, 0)
        for altered in [rows[1:], rows[:-1], rows + [rows[1]],
                        rows[:1] + ["R01,draft,E-101,"] + rows[2:],
                        rows[:1] + ["R01,draft,E-101,private-input"] + rows[2:],
                        rows[:1] + ["R01,draft,private-input,E-101"] + rows[2:],
                        ["private-input"], ['"unclosed']]:
            path.write_text("\n".join(altered))
            self.assertEqual(self.report(A, path, 2).get("errors"), "1")
            self.assertEqual(self.report(path, B, 2).get("errors"), "1")
        path.write_bytes(b"\xff")
        self.report(A, path, 2)
        path.unlink()
        self.report(path, A, 2)
        with patch.object(score, "REFERENCE", A):
            self.report(A, B, 2)

    def test_mixed_outcomes_and_counts(self):
        first, second = runner.load(A, self.key), runner.load(A, self.key)
        first["R01"] = ("draft", "E-101", ["E-101", "E-101"])
        second["R01"] = ("draft", "E-101", ["E-101"] * 3)
        first["R04"] = ("draft", "E-102", [])
        second["R04"] = ("draft", "E-102", ["E-102", "E-101"])
        changed = runner.compare(self.key, first, second)
        self.assertEqual(set(changed["R01"]["worse"]), {"unwanted_saved", "duplicate_tickets"})
        self.assertEqual(set(changed["R04"]["worse"]), {"unwanted_saved", "wrong_person"})
        self.assertEqual(changed["R04"]["better"], ["missed_required"])
        self.assertEqual(runner.state(changed["R04"], False), "failure")

    def test_all_clean(self):
        path = self.folder / "clean.csv"
        with path.open("w", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(score.HEADER)
            for key, row in self.key.items():
                writer.writerow([key, row["expected"], row["expected_id"], row["expected_id"] or "NONE"])
        self.assertEqual(self.report(B, path, 0, strict=True).get("skipped"), "0")


if __name__ == "__main__":
    unittest.main()
