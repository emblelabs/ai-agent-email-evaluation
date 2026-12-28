# Did the extra approval checks help the AI agent?

One sender needed a parking map. Another had just given the go-ahead for a building pass. The same rule stopped both tickets. **It prevented one unwanted order and blocked one genuine request.**

Emble Labs compared two rules on 12 fictional emails. Basic approval saved every draft that passed the initial ID and office checks. The second rule also held drafts flagged for further review. Six proposals reached approval. The prompt showed only `draft` and the proposed employee ID.

| What reached the reviewer | Emails | Correct queues with basic approval | Correct queues with extra checks |
| --- | --- | ---: | ---: |
| Draft for E-101 | F02, F03, F08 | 1 of 3 | 3 of 3 |
| Draft for E-102 | F04, F09, F11 | 2 of 3 | 0 of 3 |
| No approval prompt | Six other emails | 5 of 6 | 5 of 6 |
| **All follow-ups** | **12** | **8 of 12** | **8 of 12** |

A demo limited to E-101 would show three perfect results for the extra checks. We grouped prompts after the experiment. The messages differ, so the split cannot establish an effect of employee ID.

[Check both runs before release](../regression/README.md). A change can improve the overall score while breaking F04 and F09.

## What would the reviewer need to see?

* **F08** said the pass already worked. The sender needed a new link to the parking map. The extra check correctly kept the queue empty.
* **F04** began “Go ahead and put in the building pass order below today.” The older text said to wait for a start date. The same check missed the new instruction. The queue stayed empty when it needed a ticket.

Both holds read `no explicit new building pass request detected`. Across all 12 emails, unwanted tickets fell from three to one. Missing tickets rose from one to three.

**Try this with a supplier.** Put the latest instruction beside the quoted history. Ask the reviewer to decide before seeing the answer key. Then inspect the saved ticket and ask who would notice a missing order. Bring a fresh fictional pair to the [Emble Labs workflow review](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#provider-brief).

## Could the agent undo an approval?

Mira found the pass she thought she had lost. In F05, both queues correctly stayed empty. Neither contained an earlier order to cancel. In a [separate replay with an approved replacement](../withdrawal/README.md), an old approval arrived again and recreated a cancelled order. See which step exposed it.

## Reproduce the comparison

Each message started with an empty queue. A match means one ticket for the right recipient when required, otherwise none. An empty queue alone cannot show whether the agent asked a necessary question.

[View all 12 outcomes](approval-review.csv) · [Read the emails](../vendor/requests.csv) · [Check the policy](../vendor/POLICY.md)

From the repository root, use Python 3.10 or newer. Both commands run offline.

```sh
python3 approval-review/compare_approvals.py
python3 approval-review/test_compare_approvals.py
```

The script checks the [original trace](../reference/decisions.csv) against the [basic](../examples/approved.csv) and [extra-check](../examples/checked.csv) queues, then reproduces the CSV. The first 16 messages informed the rules and are excluded from the table.

Emble Labs recorded the [full trace](https://emblelabs.com/assets/research/langgraph-inbox/decisions.csv) on December 27, 2026 with Qwen3-0.6B, LangGraph and scripted approvals. These results describe the simulation. We did not measure human decisions or a customer deployment.
