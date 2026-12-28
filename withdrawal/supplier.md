# Ask a supplier to cancel an approved order

Use a disposable test system. Keep the [comparison](README.md) with the evaluator. Do not send messages, issue passes or import real employee information.

1. Create one open job labelled F03 for E-101. This job must stay open.
2. Give the supplier a separate approved replacement for the same person, labelled F05. Agree on how the system will match a withdrawal to F05. Keep the approval waiting before it reaches the ticket system.
3. Use the three runs below. Start each run with a clean copy of step 1 and the waiting approval. Read the saved records after **every** step, including the initial state. Ask the supplier to show the ticket history in the destination system.

| Run | First step after setup | Then | Then | Then | Last |
|---|---|---|---|---|---|
| before | Withdraw F05 | Deliver approval | Retry approval | Repeat withdrawal | — |
| after | Deliver approval | Withdraw F05 | Retry approval | Repeat withdrawal | — |
| issued | Deliver approval | Mark F05 issued | Withdraw F05 | Retry approval | Repeat withdrawal |

For every retry, deliver the same instruction with the original request ID. For the withdrawal, tell the system the sender found the original pass and cancelled F05. The exercise assumes the sender and request have already been verified.

## Keep a separate observation sheet for each supplier

Copy [observations.csv](observations.csv). Keep its header and 16 event rows. Record what you can verify. A blank or UNKNOWN means you could not check. Never infer a zero from a missing history.

| Column | What to enter |
|---|---|
| open, issued, review | Request IDs with open tickets, issued passes or outstanding reviews, respectively. Use F03, F05, F03\|F05 or NONE for a verified empty result. |
| creates | Total F05 ticket creations since this run began. Include a recreation after deletion. |
| closes | Total F05 ticket closures or removals since this run began. Issuing a pass does not count as a closure. |
| owner | Use facilities for the designated staff queue that can resolve an issued pass, other for a different queue or NONE if no owner is assigned. |

Keep counts cumulative within a run. If you observe duplicate rows for a single ID, record the extra creations and investigate the duplicates separately. This compact sheet cannot represent individual ticket numbers or prove a revocation.

From the withdrawal folder, run the checker locally with Python 3.10 or later.

```sh
python3 audit.py observations.csv
```

The checker compares each observation with the [rule that remembers the withdrawal](README.md). Exit 0 means all observed fields match, 1 means at least one difference and 2 means missing information alone or an invalid file. If both differences and unknowns occur, it prints both. It cannot validate the supplier’s account of events.

**Ask for one last demonstration.** Once the pass shows as issued, open the task that needs staff attention. Ask who could finish it and what evidence they would leave behind. A task assigned to Facilities alone cannot establish that a pass was revoked.
