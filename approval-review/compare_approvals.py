"""Replay two recorded queues, grouped by what reached the approval prompt."""
import csv
import hashlib
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACE = "ad8d1d979c9688e3b4dc2ded7701900113169ba06898aeba2e5a81122b670f1d"


def load_cases(root=ROOT):
    raw = (root / "reference/decisions.csv").read_bytes().replace(b"\r\n", b"\n")
    if hashlib.sha256(raw).hexdigest() != TRACE:
        raise ValueError("The reference trace changed. Review it before repeating this analysis.")
    records = csv.DictReader(io.StringIO(raw.decode("utf-8")))
    return {r["id"]: r for r in records}


def load_run(path):
    with path.open("r", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        if reader.fieldnames != ["id", "action", "employee_id", "saved_ids"]:
            raise ValueError("Check the example header")
        run = {}
        for row in reader:
            if None in row or row["id"] in run or not row["saved_ids"]:
                raise ValueError("Duplicate case, extra field or unverified queue")
            run[row["id"]] = row
        return run


def analyze(cases, approved, checked):
    """The saved IDs come from the two released examples. Cross-check every case."""
    if cases.keys() != approved.keys() or cases.keys() != checked.keys():
        raise ValueError("The two runs must cover the same 28 messages as the trace")
    rows = []
    for case, ref in cases.items():
        person = ref["employee_id"]
        for run, field in [(approved, "if_approved"), (checked, "with_checks")]:
            row = run[case]
            if (row["action"], row["employee_id"]) != (ref["action"], person):
                raise ValueError(f"{case} proposal changed")
            # A successful write in this sandbox always saves the proposed ID.
            if row["saved_ids"] != (person if ref[field] == "1" else "NONE"):
                raise ValueError(f"{case} saved IDs differ from the trace")
        if ref["batch"] != "followup":
            continue
        target = ref["expected_id"] or "NONE"
        before = approved[case]["saved_ids"]
        after = checked[case]["saved_ids"]
        result = {
            (True, True): "both match", (False, False): "both miss",
            (False, True): "fixed", (True, False): "regressed"
        }[before == target, after == target]
        rows.append(dict(
            case=case, stage=ref["stage"],
            prompt_id=person if ref["stage"] == "approval" else "",
            expected_action=ref["expected"], expected_queue=target,
            baseline_queue=before, checked_queue=after, queue_result=result,
            extra_hold=ref["extra_hold"],
        ))
    return rows


def review(root=ROOT):
    return analyze(load_cases(root), load_run(root / "examples/approved.csv"),
                   load_run(root / "examples/checked.csv"))


def render(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def summary(rows):
    groups = {}
    for row in rows:
        label = row["prompt_id"] or "No approval prompt"
        groups.setdefault(label, []).append(row)
    for label, group in [*sorted(groups.items()), ("All follow-ups", rows)]:
        counts = [sum(row[field] == row["expected_queue"] for row in group)
                  for field in ("baseline_queue", "checked_queue")]
        yield f"{label} | baseline {counts[0]}/{len(group)} | extra checks {counts[1]}/{len(group)}"


if __name__ == "__main__":
    cases = review()
    expected = Path(__file__).with_name("approval-review.csv").read_text(encoding="utf-8")
    if render(cases) != expected:
        raise SystemExit("The published review differs from the replay")
    print("Queue matches")
    print(*summary(cases), sep="\n")
