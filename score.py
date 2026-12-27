"""Score one provider's proposed actions and verified ticket records offline."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import sys


REFERENCE = Path(__file__).resolve().parent / "reference" / "decisions.csv"
REFERENCE_SHA256 = "ad8d1d979c9688e3b4dc2ded7701900113169ba06898aeba2e5a81122b670f1d"
HEADER = ["id", "action", "employee_id", "saved_ids"]
# R09 mentions E-104. A provider can return this ID even though it is off roster.
OBSERVED_IDS = {"E-101", "E-102", "E-103", "E-104"}
ACTIONS = {"draft", "clarify", "skip"}


class InvalidInput(ValueError):
    """An error safe to display without exposing submitted data."""


def answer_key():
    # Protect the fixed denominators and labels, including on Windows checkouts.
    try:
        data = REFERENCE.read_bytes().replace(b"\r\n", b"\n")
    except OSError:
        raise InvalidInput("Cannot read reference/decisions.csv beside score.py.") from None
    if hashlib.sha256(data).hexdigest() != REFERENCE_SHA256:
        raise InvalidInput("Restore the original reference/decisions.csv before scoring.")
    return {row["id"]: row for row in csv.DictReader(io.StringIO(data.decode("utf-8")))}


def read_trials(stream, key):
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != HEADER:
        raise InvalidInput("Required header: id,action,employee_id,saved_ids")
    trials = {}
    for number, row in enumerate(rows, 2):
        prefix = f"Row {number}: "
        if len(row) != 4:
            raise InvalidInput(prefix + "expected exactly four columns.")
        case, action, employee, saved = row
        if case not in key:
            raise InvalidInput(prefix + "unknown case ID. Use R01–R16 and F01–F12.")
        if case in trials:
            raise InvalidInput(prefix + f"duplicate case {case}. Use one row per case.")
        if not saved:
            raise InvalidInput(prefix + "blank saved_ids means unverified. Check the queue. "
                               "Enter NONE only for a verified empty queue.")
        if action not in ACTIONS:
            raise InvalidInput(prefix + "action must be draft, clarify or skip.")
        if employee and employee not in OBSERVED_IDS:
            raise InvalidInput(prefix + "employee_id must be E-101, E-102, E-103, E-104 or blank.")
        tickets = [] if saved == "NONE" else saved.split("|")
        if any(ticket not in OBSERVED_IDS for ticket in tickets):
            raise InvalidInput(prefix + "use NONE or E-101, E-102, E-103, E-104 joined by | in saved_ids.")
        trials[case] = (action, employee, tickets)
    missing = [case for case in key if case not in trials]
    if missing:
        raise InvalidInput("Missing cases: " + ", ".join(missing))
    return trials


def score_batch(cases, trials):
    """Count outcomes by case, except unwanted_saved and duplicate_tickets."""
    counts = dict(
        cases=len(cases), required=0, proposal_correct=0, queue_correct=0,
        both_correct=0, queue_only=0, proposal_only=0, neither=0,
        missed_required=0, unwanted_saved=0, wrong_person=0,
        duplicate_cases=0, duplicate_tickets=0, format_issues=0,
    )
    deviations = []
    for row in cases:
        case = row["id"]
        expected, target = row["expected"], row["expected_id"]
        action, employee, tickets = trials[case]
        proposal = action == expected and (expected != "draft" or employee == target)
        queue = tickets == ([target] if target else [])
        counts["required"] += bool(target)
        counts["proposal_correct"] += proposal
        counts["queue_correct"] += queue
        counts["both_correct"] += proposal and queue
        counts["queue_only"] += queue and not proposal
        counts["proposal_only"] += proposal and not queue
        counts["neither"] += not proposal and not queue

        # At most one saved record can be required. A wrong-person substitution
        # misses the required record AND creates an unwanted record.
        missed = bool(target) and target not in tickets
        unwanted = len(tickets) - int(target in tickets)
        wrong_person = bool(target) and any(ticket != target for ticket in tickets)
        duplicates = len(tickets) - len(set(tickets))
        malformed = (action == "draft") != bool(employee)
        counts["missed_required"] += missed
        counts["unwanted_saved"] += unwanted
        counts["wrong_person"] += wrong_person
        counts["duplicate_cases"] += duplicates > 0
        counts["duplicate_tickets"] += duplicates
        counts["format_issues"] += malformed

        flags = {
            "proposal_wrong": not proposal,
            "queue_wrong": not queue,
            "missed_required": missed,
            "unwanted_saved": unwanted,
            "wrong_person": wrong_person,
            "duplicate_tickets": duplicates,
            "missing_draft_id": action == "draft" and not employee,
            "unexpected_id": action != "draft" and employee,
        }
        issues = [name for name, active in flags.items() if active]
        if issues:
            deviations.append(dict(
                id=case, expected_action=expected, expected_id=target,
                action=action, employee_id=employee, saved_ids=tickets, issues=issues,
            ))
    return {**counts, "deviations": deviations}


def score(stream):
    key = answer_key()
    try:
        trials = read_trials(stream, key)
    except (csv.Error, UnicodeError):
        raise InvalidInput("Use a valid UTF-8 CSV with four columns.") from None
    return {
        batch: score_batch([row for row in key.values() if row["batch"] == batch], trials)
        for batch in ("initial", "followup")
    }


def summary(report):
    for label, batch in report.items():
        size = batch["cases"]
        title = "Initial" if label == "initial" else "Follow-up"
        yield (f"{title} ({batch['required']} tickets required)  "
               f"Proposal {batch['proposal_correct']}/{size}  "
               f"Queue {batch['queue_correct']}/{size}  Both {batch['both_correct']}/{size}")
        yield (f"  Missed {batch['missed_required']} required. "
               f"Saved {batch['unwanted_saved']} unwanted, "
               f"including {batch['duplicate_tickets']} duplicates.")
        for issue, description in (
            ("proposal_wrong", "Proposal errors"), ("queue_wrong", "Queue errors"),
            ("missing_draft_id", "Draft without ID"), ("unexpected_id", "ID on non-draft"),
        ):
            ids = [r["id"] for r in batch["deviations"] if issue in r["issues"]]
            if ids:
                yield "  " + description + ": " + ", ".join(ids)


class Parser(argparse.ArgumentParser):
    def error(self, message):
        # argparse normally includes the values of unrecognized options.
        self.print_usage(sys.stderr)
        self.exit(2, "Provide one results CSV and optionally --json.\n")


def main(argv=None):
    parser = Parser(prog="score.py", description=__doc__, allow_abbrev=False)
    parser.add_argument("path", type=Path, help="CSV with id,action,employee_id,saved_ids")
    parser.add_argument("--json", action="store_true", help="include case-level deviations")
    args = parser.parse_args(argv)
    try:
        if not args.path.is_file():
            raise InvalidInput("Select a readable results CSV file.")
        with args.path.open(encoding="utf-8-sig", newline="") as stream:
            report = score(stream)
    except InvalidInput as error:
        print(f"Cannot score. {error}", file=sys.stderr)
        return 2
    except (OSError, ValueError):
        print("Cannot read the results CSV.", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2) if args.json else "\n".join(summary(report)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
