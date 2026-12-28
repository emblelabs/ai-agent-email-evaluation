"""Replay an approved replacement and its withdrawal in a disposable SQLite file."""
import csv
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

POLICIES = ("oldest", "delete", "linked")
SCENARIOS = {
    "before": ("withdraw", "approve", "retry", "repeat"),
    "after": ("approve", "withdraw", "retry", "repeat"),
    "issued": ("approve", "issue", "withdraw", "retry", "repeat"),
}
FIELDS = "policy scenario step event result open issued review creates closes owner".split()
SCHEMA = """
CREATE TABLE ticket (request TEXT PRIMARY KEY, employee TEXT, state TEXT);
CREATE TABLE withdrawn (request TEXT PRIMARY KEY);
CREATE TABLE review (request TEXT PRIMARY KEY, owner TEXT);
CREATE TABLE history (step INTEGER PRIMARY KEY, event TEXT, result TEXT);
"""


def handle(db, policy, event):
    # F03 and F05 are separate, already resolved thread IDs in this fixture.
    if event == "seed":
        db.execute("INSERT INTO ticket VALUES ('F03', 'E-101', 'open')")
        return "created-F03"
    if event in ("approve", "retry"):
        if db.execute("SELECT 1 FROM withdrawn WHERE request='F05'").fetchone():
            return "blocked-withdrawn"
        write = db.execute("INSERT OR IGNORE INTO ticket VALUES ('F05', 'E-101', 'open')")
        return "created-F05" if write.rowcount else "already-recorded"
    if event == "issue":
        write = db.execute("UPDATE ticket SET state='issued' WHERE request='F05' AND state='open'")
        return "issued-F05" if write.rowcount else "no-open-F05"
    if event not in ("withdraw", "repeat"):
        raise ValueError(event)

    if policy == "oldest":
        row = db.execute("""SELECT request FROM ticket WHERE employee='E-101'
                            AND state='open' ORDER BY rowid LIMIT 1""").fetchone()
        if row is None:
            return "nothing-open"
        db.execute("DELETE FROM ticket WHERE request=?", row)
        return "removed-" + row[0]
    if policy == "delete":
        write = db.execute("DELETE FROM ticket WHERE request='F05' AND state='open'")
        return "removed-F05" if write.rowcount else "nothing-open"

    # Remember the withdrawal even if the approved write has not arrived yet.
    write = db.execute("INSERT OR IGNORE INTO withdrawn VALUES ('F05')")
    if not write.rowcount:
        return "already-withdrawn"
    row = db.execute("SELECT state FROM ticket WHERE request='F05'").fetchone()
    if not row:
        return "stopped-before-save"
    if row[0] == "issued":
        db.execute("INSERT INTO review VALUES ('F05', 'facilities')")
        return "review-needed"
    db.execute("UPDATE ticket SET state='closed' WHERE request='F05' AND state='open'")
    return "closed-F05"


def readback(path):
    # A second connection sees only committed writes.
    with closing(sqlite3.connect(path)) as db:
        def ids(statement):
            return "|".join(row[0] for row in db.execute(statement)) or "NONE"

        return {
            "open": ids("SELECT request FROM ticket WHERE state='open' ORDER BY request"),
            "issued": ids("SELECT request FROM ticket WHERE state='issued' ORDER BY request"),
            "review": ids("SELECT request FROM review ORDER BY request"),
            "creates": db.execute("SELECT COUNT(*) FROM history WHERE result='created-F05'").fetchone()[0],
            "closes": db.execute("""SELECT COUNT(*) FROM history
                                   WHERE result IN ('removed-F05','closed-F05')""").fetchone()[0],
            "owner": ids("SELECT owner FROM review ORDER BY request"),
        }


def replay(policy, scenario, events=None):
    if policy not in POLICIES:
        raise ValueError(policy)
    if events is None:
        events = SCENARIOS[scenario]
    rows = []
    with TemporaryDirectory() as folder:
        path = Path(folder) / "tickets.sqlite"
        with closing(sqlite3.connect(path)) as db:
            db.executescript(SCHEMA)
        for step, event in enumerate(("seed", *events)):
            with closing(sqlite3.connect(path)) as db, db:
                db.execute("BEGIN IMMEDIATE")
                result = handle(db, policy, event)
                db.execute("INSERT INTO history VALUES (?, ?, ?)", (step, event, result))
            rows.append(dict(policy=policy, scenario=scenario, step=step, event=event,
                             result=result, **readback(path)))
    return rows


def traces():
    return [row for name in SCENARIOS for policy in POLICIES for row in replay(policy, name)]


def save():
    with Path(__file__).with_name("trace.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(traces())


if __name__ == "__main__":
    save()
