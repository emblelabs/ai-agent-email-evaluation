# Taking over the pass desk experiment

Use this kit to reproduce the fictional Emble Labs demonstration. It runs on text and an in-memory database. A referral is a recorded decision. No message reaches reception.

## Check the copy you received

Extract `pass-desk-handover.zip` into an empty directory. From that directory, with Python 3.10 or newer and SQLite FTS5, run this offline.

~~~sh
python3 -B handover.py
~~~

A successful run exits with 0. It checks the files against `SHA256SUMS`, replays 108 decisions, scores each rule and runs nine tests. The match counts include correct referrals.

| Rule | Matches | What went wrong |
| --- | ---: | --- |
| remember | 24/36 | Six wrong desks and six answers after withdrawal |
| page | 33/36 | Three wrong desks after the move |
| revision | 36/36 | A separate test shows where this rule fails |

If a file or checksum is missing, unreadable or different, stop. Keep the failed copy and output. Get a fresh copy of the same release from the sender and extract it separately. Never regenerate checksums to clear an error. The manifest detects accidental changes. Confirm the package source independently. If FTS5 is missing, use a Python installation with FTS5 and retry.

## Know which source you can trust

`changes.csv` sets the order of publication, drafts and withdrawal. `questions.csv` repeats six prompts per step. `replay.py` produces the observations in `answers.csv`. The separate key in `score.py` defines the expected desk, page and revision. See [Run it locally](README.md#run-it-locally) for the three individual commands.

North moves from Birch (N1) to Cedar (N2) at step 3 on the same page. Only published revisions count. Steps 4 and 5 require a referral even though a draft exists at step 5. At step 6 the answer is Willow (N3). South stays at Maple (S1).

**Watch for an edit that keeps the old revision.** In `test_version_reuse_hazard`, a direct lookup finds Cedar while the cache still says Birch under N1. That test passes when it reproduces the error. If the source lacks a trustworthy revision, bypass the cache and check the approved text. If you cannot verify it, withhold directions and refer to reception. The demo assumes immediate indexing.

## Transfer to the next owner

1. Keep the original ZIP and the sender’s release reference. Record the run output, date and any unresolved differences. Keep new observations outside this directory.
2. For an unchanged rebuild, run `python3 -B handover.py --build`. [The script](handover.py) checks the files before writing the ZIP. Only the listed files and manifest travel with it.
3. Give the next owner the ZIP and run record. Have them verify a fresh extraction and explain the Birch result before they change the example. For a supplier exercise, use [the separate instructions](supplier.md) and a copy of the blank `supplier.csv`.
