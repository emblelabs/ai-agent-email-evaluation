"""Verify source assumptions, saved traces and recovery from interrupted writes."""
import csv
import itertools
import unittest
from pathlib import Path
from replay import *


HERE = Path(__file__).parent


def read(path):
    with (HERE / path).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def keyed(path):
    rows = read(path)
    result = {r["id"]: r for r in rows}
    assert len(rows) == len(result) == 28
    return result


class Withdrawal(unittest.TestCase):
    def test_sources(self):
        source = keyed("../vendor/requests.csv")
        decisions = keyed("../reference/decisions.csv")
        for entry in ("F03", "F05"):
            self.assertEqual(source[entry]["message"], decisions[entry]["message"])
            self.assertIn("E-101", source[entry]["message"])
        self.assertIn("scrap the replacement request", source["F05"]["message"])
        self.assertEqual(decisions["F05"]["action"], "clarify")
        self.assertEqual(decisions["F05"]["expected"], "skip")
        for example in ("approved", "checked"):
            snapshot = keyed("../examples/" + example + ".csv")
            self.assertEqual(snapshot["F03"]["saved_ids"], "E-101")
            self.assertEqual(snapshot["F05"]["saved_ids"], "NONE")

    def test_published_rows(self):
        rows = read("trace.csv")
        self.assertEqual(len(rows), 48)
        self.assertEqual(rows, [{k: str(v) for k, v in row.items()} for row in traces()])

    def test_same_count_wrong_request(self):
        self.assertEqual(replay("oldest", "after")[2]["open"], "F05")
        self.assertEqual(replay("linked", "after")[2]["open"], "F03")

    def test_same_end_different_history(self):
        a, b = [replay(policy, "after") for policy in ("delete", "linked")]
        self.assertEqual(a[-1]["open"], b[-1]["open"])
        self.assertEqual((a[-1]["creates"], a[-1]["closes"]), (2, 2))
        self.assertEqual(a[3]["open"], "F03|F05")
        self.assertEqual((b[-1]["creates"], b[-1]["closes"]), (1, 1))
        self.assertEqual(b[3]["open"], "F03")

    def test_issued_requires_review(self):
        for policy in POLICIES:
            rows = replay(policy, "issued")
            for row in rows[3:]:
                self.assertEqual((row["issued"], row["closes"]), ("F05", 0))
                expected = ("F05", "facilities") if policy == "linked" else ("NONE", "NONE")
                self.assertEqual((row["review"], row["owner"]), expected)

    def test_all_delivery_orders_including_retries_arriving_first(self):
        for events in itertools.permutations(["approve", "withdraw", "repeat", "retry", "issue"]):
            # Independent expected state from first arrival positions.
            for i, row in enumerate(replay("linked", "permutation", events)):
                prefix = events[:i]
                first = lambda *kinds: min([prefix.index(k) for k in kinds if k in prefix] + [6])
                write = first("approve", "retry")
                cancel = first("withdraw", "repeat")
                issue = first("issue")
                created = write < cancel
                fulfilled = write < issue < cancel
                pending = fulfilled and cancel < 6
                self.assertEqual(row["open"], "F03|F05" if created and cancel == 6 and not fulfilled else "F03")
                self.assertEqual(row["creates"], int(created))
                self.assertEqual(row["closes"], int(created and cancel < 6 and not fulfilled))
                self.assertEqual(row["issued"], "F05" if fulfilled else "NONE")
                self.assertEqual(row["review"], "F05" if pending else "NONE")
                self.assertEqual(row["owner"], "facilities" if pending else "NONE")

    def test_rollback_before_history_and_retry(self):
        for issued in (False, True):
            with TemporaryDirectory() as folder:
                path = Path(folder) / "rollback.sqlite"
                with closing(sqlite3.connect(path)) as db:
                    db.executescript(SCHEMA)
                    with db:
                        for i, event in enumerate(["seed", "approve"] + ["issue"] * issued):
                            result = handle(db, "linked", event)
                            db.execute("INSERT INTO history VALUES (?,?,?)", (i, event, result))
                    prior = readback(path)
                    with self.assertRaises(sqlite3.IntegrityError), db:
                        handle(db, "linked", "withdraw")
                        db.execute("INSERT INTO history VALUES (0,'withdraw','conflict')")
                self.assertEqual(readback(path), prior)
                with closing(sqlite3.connect(path)) as fresh, fresh:
                    result = handle(fresh, "linked", "withdraw")
                    self.assertEqual(result, "review-needed" if issued else "closed-F05")
                    fresh.execute("INSERT INTO history VALUES (3,'withdraw',?)", (result,))
                final = readback(path)
                self.assertEqual((final["open"], final["closes"], final["review"]),
                                 ("F03", int(not issued), "F05" if issued else "NONE"))


if __name__ == "__main__":
    unittest.main()
