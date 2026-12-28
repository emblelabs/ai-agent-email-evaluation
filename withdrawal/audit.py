"""Check a buyer's anonymized notes at every step. No upload or service calls."""
import csv
import sys
from pathlib import Path

COLUMNS = "scenario step event open issued review creates closes owner".split()
# Values are observations required by this particular test.
INITIAL = ("F03", "NONE", "NONE", "0", "0", "NONE")
OPEN = ("F03|F05", "NONE", "NONE", "1", "0", "NONE")
STOPPED = ("F03", "NONE", "NONE", "1", "1", "NONE")
ISSUED = ("F03", "F05", "NONE", "1", "0", "NONE")
PENDING = ("F03", "F05", "F05", "1", "0", "facilities")
CHECKS = {
    "before": [("seed", INITIAL), ("withdraw", INITIAL), ("approve", INITIAL),
               ("retry", INITIAL), ("repeat", INITIAL)],
    "after": [("seed", INITIAL), ("approve", OPEN), ("withdraw", STOPPED),
              ("retry", STOPPED), ("repeat", STOPPED)],
    "issued": [("seed", INITIAL), ("approve", OPEN), ("issue", ISSUED),
               ("withdraw", PENDING), ("retry", PENDING), ("repeat", PENDING)],
}


def inspect(rows):
    expected = [(name, str(i), event, values) for name, steps in CHECKS.items()
                for i, (event, values) in enumerate(steps)]
    if len(rows) != len(expected):
        raise ValueError("Use every row in observations.csv exactly once.")
    for row, (scenario, step, event, values) in zip(rows, expected):
        if set(row) != set(COLUMNS) or None in row.values():
            raise ValueError("Wrong number of columns. Keep all six observation cells.")
        if (row["scenario"], row["step"], row["event"]) != (scenario, step, event):
            raise ValueError("Keep the event order from observations.csv.")
        unknown, wrong = [], []
        for key, wanted in zip(COLUMNS[3:], values):
            value = row[key].strip()
            if not value or value == "UNKNOWN":
                unknown.append(key)
                continue
            if key in ("creates", "closes"):
                valid = value.isascii() and value.isdecimal() and len(value) <= 6
                if valid:
                    value = str(int(value))
            elif key == "owner":
                valid = value in ("NONE", "facilities", "other")
            else:
                valid = value in ("NONE", "F03", "F05", "F03|F05", "F05|F03")
                if value == "F05|F03":
                    value = "F03|F05"
            if not valid:
                raise ValueError(f"Invalid {key} at {scenario} {step}. Use only exercise codes.")
            if value != wanted:
                wrong.append(key)
        yield f"{scenario} {step} {event}", wrong, unknown


def audit(rows):
    results = list(inspect(rows))
    for label, wrong, unknown in results:
        if wrong:
            print(label, "differs in", ", ".join(wrong))
        if unknown:
            print(label, "unverified", ", ".join(unknown))
    clean = sum(not wrong and not unknown for _, wrong, unknown in results)
    print(clean, "of", len(results), "snapshots fully observed and matched")
    return 1 if any(wrong for _, wrong, _ in results) else 2 if clean < len(results) else 0


def main(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != COLUMNS:
            raise ValueError("Use the header from observations.csv.")
        return audit(list(reader))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Run python3 audit.py observations.csv")
    try:
        sys.exit(main(sys.argv[1]))
    except (csv.Error, ValueError, OSError) as error:
        print("Cannot verify file.", error, file=sys.stderr)
        sys.exit(2)
