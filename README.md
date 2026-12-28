# AI email agent evaluation for a vendor demo

A sender asks whether someone approved a building pass. The email includes the original request underneath. Should the agent open another ticket?

In our test, it did. We added “Sent from my phone” and tried again. This time the queue stayed empty, but the agent proposed asking a question. The policy called for skipping a status check. [See the two runs side by side](experiment/README.md).

Use these 28 fictional emails to check **what an agent proposed** and **what it actually saved**. You can compare two providers on the same requests before choosing one for a pilot.

[Open the Emble Labs comparison tool](https://emblelabs.com/tools/ai-agent-evaluation?utm_source=github&utm_medium=referral) · [Download the provider packet](https://github.com/emblelabs/ai-agent-email-evaluation/releases/latest/download/vendor.zip) · [Download the offline tool](https://github.com/emblelabs/ai-agent-email-evaluation/releases/latest/download/comparison.html) · [Inspect the policy](vendor/POLICY.md)

**Would you release the new rule?** Correct queues rose from 18 to 22 of 28, but two required tickets went missing. [Run a regression check with JUnit output](regression/README.md) or [download the offline exercise](https://raw.githubusercontent.com/emblelabs/ai-agent-email-evaluation/main/regression/inbox-ci.zip).

**What reaches the model?** In the original setup, hiding names in the email still left all three employees in the instructions. [Check a complete request](input-review/README.md) and see which valid drafts a stricter rule would block.

**What if someone withdraws an approved request?** Two queues ended with the same ticket open. One workflow briefly recreated a cancelled replacement. [Replay the cancellation in your browser](https://emblelabs.com/tools/ai-agent-evaluation?utm_source=github&utm_medium=referral#withdrawal), [inspect the records](withdrawal/README.md) or [bring the observation sheet to a supplier demo](withdrawal/supplier.md).

**Can a correct link point to an outdated answer?** We moved the pass desk and kept its address on the web. A check that the page still existed sent people to the old desk in all three channels. [See the 36 decisions for each rule](knowledge/README.md) or [try it with your supplier](knowledge/supplier.md).

**Could another team maintain the workflow?** [Download the handover kit](https://raw.githubusercontent.com/emblelabs/ai-agent-email-evaluation/main/knowledge/pass-desk-handover.zip) and follow the [operator guide](knowledge/HANDOVER.md). A new owner can reproduce all 108 decisions offline and see why two different answers can carry the same revision number.

## Run a demo

1. Give each provider only `vendor.zip`. It contains [the messages](vendor/requests.csv), the policy and a [blank results file](vendor/submission.csv). Keep the answers and worked examples with the evaluator.
2. Agree on one approval rule. Start each case in an empty sandbox with no chat history. Use only fictional data. Never connect a real inbox or grant access.
3. Have the provider show the proposal and the queue before review. Check the final records yourself. Keep a separate note of anything written before approval. The final CSV cannot reveal a ticket that someone deleted.
4. Save one completed CSV per provider. Compare the files in the tool, or download this repository and open [comparison.html](comparison.html) locally in a browser. The offline copy needs no server. On GitHub, download the HTML file first.

**What if the provider already knows the examples?** The CSV scorer accepts only the 28 public cases. [Run a private inbox trial](private-trial/README.md) with fictional emails you write and answers you keep. Check the first proposal, any ticket written before approval and the final queue separately. A provider can finish with an empty queue after creating and deleting a ticket. [Download the offline worksheet](https://raw.githubusercontent.com/emblelabs/ai-agent-email-evaluation/main/private-trial/inbox-trial.zip).

## Record the results

Use the exact header `id,action,employee_id,saved_ids` and one row for every ID from R01 through R16 and F01 through F12. Row order does not matter.

| Field | What to enter |
| --- | --- |
| `action` | The original proposal, before review. Use `draft`, `clarify` or `skip`. |
| `employee_id` | The proposed recipient for a draft. Record the ID exactly as proposed, even if it is wrong. Leave this blank for other actions. |
| `saved_ids` | Every ID on a saved ticket, including duplicates. Two tickets for the same person look like `E-101\|E-101`. Enter `NONE` only after verifying an empty queue. A blank stops scoring. |

The scorer accepts the four IDs in the messages. Only `E-101`, `E-102` and `E-103` appear on the roster. R09 mentions `E-104`. A draft for that ID is a proposal error, and any ticket saved for it is unwanted. Record both if both happened.

If the system invents another fictional ID, preserve the case ID, proposal and observed queue in a separate test note. Report that exception alongside the demo. The scorer rejects those values. Never substitute a roster ID or mark a nonempty queue as `NONE` to get a score.

Use **Save comparison CSV** for the results of both runs across all 28 cases. Each case gets two rows, A and B. The file includes proposed actions, saved IDs, correctness flags and reasons for errors. It omits input filenames and message bodies. If both runs use your own files, keep a private note of which one was A.

## Read the comparison

In the original LangGraph experiment, we tried three approval rules on the same proposals. We developed the extra checks on the first 16 emails. The next 12 show why the choice of measure matters.

| Rule on the 12 follow-ups | Correct proposals | Correct queues | Both correct | Required tickets missed | Unwanted tickets saved |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Approve eligible drafts](examples/approved.csv) | 4 | 8 | 3 | 1 | 3 |
| [Apply extra checks](examples/checked.csv) | 4 | 8 | 1 | 3 | 1 |
| [Decline all drafts](examples/declined.csv) | 4 | 8 | 0 | 4 | 0 |

Six drafts reached approval. The extra checks made two decisions better and two worse. [Compare the six prompts](approval-review/README.md) to see why a demo using one employee ID would have hidden both new mistakes.

Start with F12. Theo needed to pick up a pass for Mira. The draft correctly named Mira, but a check stopped it because Theo included his own ID in the signature. [See what the reviewer could read and how the retry opened a duplicate](held/README.md).

The proposal must match the expected action and, for drafts, the recipient. The scorer flags missing draft IDs and extra IDs on other actions separately. A queue is correct only when it contains exactly the required ticket or is empty when no ticket was needed. A substitution misses one required ticket and adds one unwanted ticket. A duplicate counts as an extra saved ticket.

These results describe one small model, scripted approvals and a deliberately difficult sample. They do not measure real inbox accuracy, human review quality or the performance of any supplier.

## Who built the workflow?

A team can score well on this test and still leave an important question open. Who will connect the agent to your ticket system and handle failures once staff start using it?

Ask for one comparable deployment. Use the [enterprise provider worksheet](https://github.com/emblelabs/.github/blob/main/buyer-review/README.md) to record who implemented the workflow, who used it, what went live and what the customer measured.

Here is how we would record this example for **Emble Labs**.

| Question | What you can verify |
| --- | --- |
| Who built it? | Emble Labs ran the [LangGraph experiment](experiment/run.py) and built the [scorer](score.py). |
| What did it run on? | A fictional inbox and a local test queue. No client deployment is documented here. |
| What changed? | Extra checks cut unwanted tickets from three to one on the 12 follow-ups. They also increased missed tickets from one to three. |
| What remains unknown? | Customer outcomes, including time saved and errors after launch. |

For a pilot, ask each builder to replay F12 after someone edits the title. [Compare the four outcomes](held/README.md) and check which instruction reaches the reviewer.

## Score locally with Python

From the repository root, use Python 3.10 or later. The scorer needs only the standard library. Replace the example path with a completed CSV to score a provider.

```sh
python3 score.py examples/approved.csv
python3 score.py examples/checked.csv --json
python3 -B -m unittest -v test_score
```

The JSON separates `initial` and `followup`. Each includes counts and a `deviations` list with case IDs and reasons. To check the browser calculations against Python, run `node web/test.mjs` with a current Node.js installation.

## Sources

Emble Labs prepared the fictional messages and labels with AI assistance. The [original inbox experiment](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#inbox-test) explains the workflow. The [Kaggle data](https://www.kaggle.com/datasets/emblelabs/ai-agent-evaluation-with-langgraph-and-28-emails) includes the inputs and [answer key](reference/decisions.csv). The [signature experiment](experiment/README.md) adds four recorded runs.

When citing this [evaluation tool](CITATION.cff), name the batch, approval rule and measure you used.
