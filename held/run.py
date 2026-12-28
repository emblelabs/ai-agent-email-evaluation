"""Replay held fictional requests in a new private Gitea fixture. No live inbox or access control."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
TRACKER = "54c9ce405126521140eb3063c3f4ffb9582dc165fd2a5515be3067addd2afd31"
OBSERVER = "b384efea886f288ab4b2a886d6f72bc705dd7cdc96ce4c945c5b4c4c19e797ed"
REQUESTS = "8f2daedb424939ce8aa5da4cd19473f60d6e9d86976f0c4c341f826c74910abc"
DECISIONS = "ad8d1d979c9688e3b4dc2ded7701900113169ba06898aeba2e5a81122b670f1d"
REVIEW = "99710c4a310c48006291224f7b5ed4b1562cb59c8caecf67d6910952a418db65"
FIELDS = "case rule stage action number title body".split()


def check(condition, message):
    if not condition:
        raise ValueError(message)


def pinned(path, digest):
    check(sha256(path.read_bytes()).hexdigest() == digest, "Unexpected input: " + path.name)
    return path


def rows(path):
    with path.open(encoding="utf8", newline="") as stream:
        return list(csv.DictReader(stream))


def desk(writer, reader, name):
    base = "/repos/emble-test/" + name
    repo = writer.request("POST", "/user/repos", {"name": name, "private": True}, 201)
    check(repo["private"] and repo["has_issues"], "Missing private issue tracker")
    writer.request("PUT", base + "/collaborators/sales-viewer", {"permission": "read"}, 204)
    rights = reader.request("GET", base)["permissions"]
    check(rights["pull"] and not rights["push"] and not rights["admin"], "Expected a read-only account")
    return base + "/issues"


def issues(client, path):
    found = client.request("GET", path + "?state=all&limit=20")
    check(len(found) < 20 and all(x["state"] == "open" for x in found), "Unexpected queue")
    return sorted(found, key=lambda x: x["number"])


def record(log, reader, path, case, rule, stage, action):
    seen = issues(reader, path)
    for row in seen or [{}]:
        log.append([case, rule, stage, action, row.get("number", ""), row.get("title", ""), row.get("body", "")])
    return seen


def retry(rule, original, current):
    if rule == "repeat":
        return "create"
    if rule == "subject":
        return "keep" if any(x["title"] == original["title"] for x in current) else "create"
    check(rule in ("reference", "missing"), "Unknown policy")
    # A missing or conflicting receipt after a lost reply is unresolved.
    if len(current) == 1 and current[0]["body"] == original["body"]:
        return "keep"
    return "escalate"


def simulate(writer, reader, items, decisions):
    log = []
    incoming = desk(writer, reader, "held-drafts")
    for case, draft in items.items():
        writer.request("POST", incoming, {"title": case + " / review " + draft["employee_id"],
                                        "body": draft["message"]}, 201)
    queue = record(log, reader, incoming, "all", "review", "triage", "review")
    check(len(queue) == len(items), "Incomplete review queue")
    for ticket, (case, draft) in zip(queue, items.items()):
        check(ticket["title"] == case + " / review " + draft["employee_id"] and
              ticket["body"] == draft["message"], "Reviewer saw different evidence")
        decision = decisions[case]
        for rule in (("repeat", "subject", "reference", "missing") if case == "F12" else ("review",)):
            path = desk(writer, reader, "orders-" + case.lower() + "-" + rule)
            check(not record(log, reader, path, case, rule, "before", "inspect"), "Nonempty initial queue")
            if decision == "clarify":
                record(log, reader, path, case, rule, "after", "clarify")
                continue
            check(decision == draft["employee_id"], "Review did not approve this draft")
            order = {"title": "Building pass for " + decision, "body": f"Request {case} / recipient {decision}"}
            # The writer never uses the response or the observer's results on retry.
            writer.request("POST", path, order, 201)
            record(log, reader, path, case, rule, "after", "approved")
            if case != "F12":
                continue
            # An independent desk edit between the accepted write and the retry.
            change = {"title": "Collect at reception"}
            if rule == "missing":
                change["body"] = "Recipient E-101"
            writer.request("PATCH", path + "/1", change, 201)
            record(log, reader, path, case, rule, "edit", "rename")
            action = retry(rule, order, issues(writer, path))
            if action == "create":
                writer.request("POST", path, order, 201)
            record(log, reader, path, case, rule, "retry", action)
            if action == "escalate":
                # The follow-up is visible on the original review record. No automatic send.
                link = incoming + "/" + str(ticket["number"])
                message = f"Verify {case} against {path.split('/')[-2]} before creating another ticket."
                writer.request("PATCH", link, {"title": "Manual check / " + case,
                                               "body": message + "\n\n" + ticket["body"]}, 201)
                seen = reader.request("GET", link)
                check(seen["state"] == "open" and seen["body"].startswith(message),
                      "Missing review instruction")
                log.append([case, rule, "triage", "escalate", seen["number"], seen["title"], seen["body"]])
    return log


def helpers(routing):
    # Import only the two reviewed modules. No project directory enters the search path.
    with TemporaryDirectory(prefix="fixture-code-") as tmp:
        for rel, digest in (("crm-handoff/tracker.py", TRACKER), ("warning-recovery/observer.py", OBSERVER)):
            data = (routing / rel).read_bytes()
            check(sha256(data).hexdigest() == digest, "Unexpected helper: " + rel)
            (Path(tmp) / Path(rel).name).write_bytes(data)
        sys.path.insert(0, tmp)
        try:
            from tracker import setup, server
            from observer import create_reader
        finally:
            sys.path.pop(0)
    return setup, server, create_reader


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("gitea", type=Path)
    parser.add_argument("routing", type=Path)
    args = parser.parse_args()
    setup, server, create_reader = helpers(args.routing.resolve())
    requests = rows(pinned(HERE.parent / "vendor/requests.csv", REQUESTS))
    source = rows(pinned(HERE.parent / "reference/decisions.csv", DECISIONS))
    items = {x["id"]: x for x in source if x["stage"] == "held"}
    check(all(x["message"] == items[x["id"]]["message"] for x in requests if x["id"] in items),
          "Source message changed")
    reviews = rows(pinned(HERE / "review.csv", REVIEW))
    decisions = {x["id"]: x["decision"] for x in reviews}
    check(len(reviews) == len(items) == 10 and decisions.keys() == items.keys(), "Missing decisions")
    with TemporaryDirectory(prefix="pass-check-") as root:
        cfg = setup(args.gitea.resolve(), Path(root).resolve())
        reader = create_reader(*cfg)
        with server(*cfg) as writer:
            who = reader.request("GET", "/user")
            check(who["login"] == "sales-viewer" and not who["is_admin"], "Unexpected observer")
            log = simulate(writer, reader, items, decisions)
    output = csv.writer(sys.stdout, lineterminator="\n")
    output.writerow(FIELDS)
    output.writerows(log)


if __name__ == "__main__":
    main()
