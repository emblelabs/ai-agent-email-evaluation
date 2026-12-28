"""Compare two complete, independently verified results files from the 28-email exercise."""

import argparse
import csv
import sys
from pathlib import Path
from xml.etree import ElementTree as ET

import score


def load(path, key):
    if not path.is_file():
        raise score.InvalidInput("Choose a regular CSV file.")
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return score.read_trials(stream, key)


def checks(row, trial):
    """Use the scorer's eight existing measures, including counts on bad queues."""
    one = score.score_batch([row], {row["id"]: trial})
    issues = one["deviations"][0]["issues"] if one["deviations"] else []
    return {
        "proposal_wrong": 1 - one["proposal_correct"],
        "queue_wrong": 1 - one["queue_correct"],
        "missing_draft_id": int("missing_draft_id" in issues),
        "unexpected_id": int("unexpected_id" in issues),
        "missed_required": one["missed_required"],
        "unwanted_saved": one["unwanted_saved"],
        "wrong_person": one["wrong_person"],
        "duplicate_tickets": one["duplicate_tickets"],
    }


def compare(key, before, after):
    results = {}
    for case, row in key.items():
        a, b = checks(row, before[case]), checks(row, after[case])
        results[case] = {
            "worse": [k for k in a if b[k] > a[k]],
            "better": [k for k in a if b[k] < a[k]],
            "remaining": [k for k in b if b[k]],
            "queues": (1 - a["queue_wrong"], 1 - b["queue_wrong"]),
        }
    return results


def state(result, strict):
    if result["worse"] or (strict and result["remaining"]):
        return "failure"
    if result["remaining"]:
        return "skipped"
    return "clean"


def describe(result):
    parts = []
    for name in ("worse", "better", "remaining"):
        if result[name]:
            parts.append(name + " " + ", ".join(result[name]))
    return " / ".join(parts) or "clean"


def summary(results, strict):
    total = len(results)
    for title, prefix in (("All", ""), ("Initial", "R"), ("Follow-up", "F")):
        group = [r["queues"] for k, r in results.items() if k.startswith(prefix)]
        print(f"{title} correct queues  {sum(a for a, b in group)} -> "
              f"{sum(b for a, b in group)} of {len(group)}", file=sys.stderr)
    for label in ("worse", "better"):
        cases = [case for case, r in results.items() if r[label]]
        print(f"Cases with {label} measures  {len(cases)}", *cases, file=sys.stderr)
    for case, r in results.items():
        if r["worse"] or r["better"] or (strict and r["remaining"]):
            print(case, describe(r), file=sys.stderr)
    statuses = [state(r, strict) for r in results.values()]
    print(f"{total} cases  {statuses.count('failure')} failed  "
          f"{statuses.count('skipped')} unresolved  {statuses.count('clean')} clean", file=sys.stderr)
    return int("failure" in statuses)


def junit(results, strict, error=None):
    """Keep reports free of submitted paths, messages, and recipient IDs."""
    suite = ET.Element("testsuite", name="Emble Labs email workflow")
    for case, r in results.items():
        entry = ET.SubElement(suite, "testcase", classname="Inbox", name=case)
        status = state(r, strict)
        if status != "clean":
            message = describe(r)
            ET.SubElement(entry, status, message=message).text = message
    if error:
        entry = ET.SubElement(suite, "testcase", classname="Inbox", name="evidence")
        ET.SubElement(entry, "error", message=error).text = error
    suite.set("tests", str(len(suite)))
    for tag, attr in (("failure", "failures"), ("skipped", "skipped"), ("error", "errors")):
        suite.set(attr, str(len(suite.findall("testcase/" + tag))))
    return ET.tostring(suite, encoding="unicode")


class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.print_usage(sys.stderr)
        self.exit(2, "Expected two result files and optional --strict or --junit flags.\n")


def main(argv=None):
    args = Parser(prog="compare_runs.py", description=__doc__, allow_abbrev=False)
    args.add_argument("baseline", type=Path)
    args.add_argument("candidate", type=Path)
    args.add_argument("--strict", action="store_true", help="fail any unresolved candidate case")
    args.add_argument("--junit", action="store_true", help="write JUnit XML to stdout")
    opt = args.parse_args(argv)
    part = "Reference"
    try:
        key = score.answer_key()
        part = "Baseline"
        baseline = load(opt.baseline, key)
        part = "Candidate"
        candidate = load(opt.candidate, key)
    except (OSError, ValueError, csv.Error) as exc:
        reason = str(exc) if isinstance(exc, score.InvalidInput) else "Cannot read this CSV."
        if "E-10" in reason:
            reason = reason.split(": ", 1)[0] + ". Check the fictional IDs in employee_id and saved_ids."
        error = part + " unavailable. " + reason
        print(error, file=sys.stderr)
        if opt.junit:
            print(junit({}, opt.strict, error=error))
        return 2
    results = compare(key, baseline, candidate)
    if opt.junit:
        print(junit(results, opt.strict))
    return summary(results, opt.strict)


if __name__ == "__main__":
    sys.exit(main())
