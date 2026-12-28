import contextlib
import io
import unittest
import audit
from replay import traces
from pathlib import Path


class Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = traces()
        cls.cases = {p: [{k: str(row[k]) for k in audit.COLUMNS}
                         for row in rows if row["policy"] == p] for p in ("linked", "oldest", "delete")}

    def test_rules(self):
        for policy, status in (("linked", 0), ("oldest", 1), ("delete", 1)):
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(audit.audit(self.cases[policy]), status)
        failures = {label: fields for label, fields, _ in audit.inspect(self.cases["delete"])}
        self.assertEqual(failures["after 3 retry"], ["open", "creates"])
        self.assertEqual(failures["after 4 repeat"], ["creates", "closes"])

    def test_blank(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(audit.main(Path(__file__).with_name("observations.csv")), 2)

    def test_all_fields_required(self):
        for i in range(16):
            for key in audit.COLUMNS[3:]:
                rows = [row.copy() for row in self.cases["linked"]]
                rows[i][key] = "UNKNOWN"
                self.assertEqual(list(audit.inspect(rows))[i][2], [key])
                if key in ("creates", "closes"):
                    rows[i][key] = "99"
                elif key == "owner":
                    rows[i][key] = "other"
                else:
                    original = self.cases["linked"][i][key]
                    rows[i][key] = "F05|F03" if original != "F03|F05" else "NONE"
                self.assertEqual(list(audit.inspect(rows))[i][1], [key])

    def test_reject_bad_input(self):
        rows = self.cases["linked"]
        for bad in (rows[:-1], rows + rows[-1:], rows[::-1], [dict(rows[0], owner="name")] + rows[1:],
                    [dict(rows[0], review="F03|F03")] + rows[1:], [dict(rows[0], extra="bad")] + rows[1:]):
            with self.assertRaises(ValueError):
                list(audit.inspect(bad))


if __name__ == "__main__":
    unittest.main()
