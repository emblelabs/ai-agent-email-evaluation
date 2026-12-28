# Can an email agent stop a request after approval?

> Found it in the lining of my bag! Please scrap the replacement request.

Mira found her building pass. Her manager had already approved a replacement. When the approval reached the ticket system a second time, **one workflow reopened the cancelled order**. A second copy of Mira’s cancellation hid the mistake.

Emble Labs tested three ways to handle that sequence in SQLite. The events are fictional. [Step through the three rules in your browser](https://emblelabs.com/tools/ai-agent-evaluation?utm_source=github&utm_medium=referral#withdrawal), [read the notebook](withdrawal.ipynb), [inspect all 48 saved states](trace.csv) or [run the exercise with a supplier](supplier.md).

## Pause the demo before the last message

Mira has two separate requests. F03 must stay open. F05 is the replacement she withdrew. Both carry the same employee ID. Here is which ticket stayed open in the **after approval** run.

| How the system handles a cancellation | On withdrawal | On approval retry | On repeated withdrawal | F05 tickets created |
|---|---|---|---|---:|
| Remove the employee’s oldest open ticket | F05 | F05 | None | 1 |
| Delete the exact open ticket | F03 | **F03 and F05** | F03 | 2 |
| Keep a withdrawal record for this request | F03 | F03 | F03 | 1 |

After the first withdrawal, every queue had one ticket. The first rule had cancelled the wrong one. At the end, the last two queues were identical. To tell them apart, ask for the ticket IDs and the write history immediately after the retry.

## Move the cancellation

Using the rule that remembers the withdrawal, we moved the same instruction to three points in time.

| When Mira cancels | F05 creations | F05 closures | What the team can verify |
|---|---:|---:|---|
| Before the approved write arrives | 0 | 0 | Neither copy of the approval opens a ticket. |
| After the ticket is saved | 1 | 1 | The saved ticket closes once. Both later messages leave it closed. |
| After the pass is marked issued | 1 | 0 | The pass still shows as issued. One review goes to Facilities. Revocation remains unconfirmed. |

The last case is a decision for a person. Who has authority to revoke the pass, and which record would confirm it happened? The other two rules leave the issued pass without an assigned review.

## What this adds to the original email test

In [the 28 messages](../vendor/requests.csv), F05 quotes an older replacement request. The [agent proposed clarification](../reference/decisions.csv) where the answer key expected a skip. Both [original approval queues](../approval-review/README.md) correctly stayed empty. Each email started from scratch.

For this separate exercise we put F03 and F05 together on purpose, assumed the earlier F05 request had approval and supplied a verified link from the withdrawal to that request. F03 represents a distinct job for the same person. In a real inbox, if the link is uncertain, ask which request the sender means before cancelling anything.

Each event runs in a transaction. A new connection reads the committed records after each step. All three rules prevent another creation while an open or issued row exists. Only the last remembers a withdrawal once the open work disappears. Retry means the **same** approved instruction arrives again. A genuinely new order needs its own identifier.

This tests sequential deliveries and scripted decisions. It does not test email understanding, simultaneous writes, a live pass issuer or a customer deployment. No supplier has been scored here.

## Reproduce the result

From the repository root with Python 3.10 or later, run these commands offline. The first rewrites [trace.csv](trace.csv) from the simulation.

```sh
python3 withdrawal/replay.py
python3 -B withdrawal/test_replay.py
python3 -B withdrawal/test_audit.py
```

[Read the event rules](replay.py) · [Check the observations](audit.py) · [Compare the original approvals](../approval-review/approval-review.csv)

## Choosing a workflow provider

If your ticketing system can demonstrate these stops, start with its built-in rules. If approvals and issuing happen in different systems, ask the integrator to show the record that joins them and the person who handles exceptions. Emble Labs builds custom AI agents and workflows for teams with that integration problem.

[See the Emble Labs inbox demo](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#inbox-test) · [Compare two suppliers on the original emails](https://emblelabs.com/tools/ai-agent-evaluation?utm_source=github&utm_medium=referral) · [Book a 10-minute call](https://emblelabs.com/book?utm_source=github&utm_medium=referral)
