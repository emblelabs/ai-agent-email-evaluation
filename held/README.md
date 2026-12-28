# Recovering a held email without opening a second ticket

Theo asked for a pass for Mira and signed the email with his own employee ID. The agent picked Mira correctly. A check saw two IDs and held the draft. Who would notice?

Emble Labs put [all ten held drafts](observed.csv?plain=1#L2-L13) from the 28-message study in a private, local Gitea review queue. A read-only user could see the proposed recipient and the original email together. We supplied [review decisions](review.csv) from the fictional policy. Three cases needed an order, including Mira’s. Seven needed clarification. The test wrote tickets for the three and left the other seven order queues empty. It sent no requests for clarification.

## What if the desk edits the ticket?

For Mira’s request, F12, we discarded the successful response to simulate a lost reply. We then changed the title to “Collect at reception.” Each trial started with its own empty order queue.

| On the next attempt | Open orders | Read-only evidence |
|---|---:|---|
| Submit again | 2 | [The same request appears twice](observed.csv?plain=1#L32-L36) |
| Look for the original title | 2 | [The new title hides the first order](observed.csv?plain=1#L37-L41) |
| Compare the original request number and recipient in the body | 1 | [The edited order stays open](observed.csv?plain=1#L42-L45) |
| Remove the request number as well, then use the same comparison | 1 | [A manual check appears on the original review item](observed.csv?plain=1#L46-L53) |

**One open order can mean two different things.** In the last trial the integration could no longer prove which request created it. It left the order alone and added instructions to review item 10. A buyer should ask to see that instruction from a staff account before accepting a demo.

[Compare email automation providers](https://emblelabs.com/tools/ai-agent-evaluation?utm_source=github&utm_medium=referral) · [Discuss an integration with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral)

## Check the records

Run `python3 -B test_run.py` from this folder with Python 3.10 or later. Four offline checks compare the source labels, reviewer view and retries. The CSV shows each issue visible at each step. A blank issue number means the queue was checked and empty. Case, rule, stage and action label the test steps. Number, title and body came from the read-only account. For the final escalation we read the changed review item directly.

For a full replay, use your own trusted local Gitea 28.5.0 executable, Git and a copy of the [routing project](https://github.com/emblelabs/support-ticket-routing) at [revision 37549ff](https://github.com/emblelabs/support-ticket-routing/blob/37549fffd86308e73b3d7fe079144a81ee1d79f2/crm-handoff/tracker.py). The script verifies both shared helpers and all three inputs. Run as a regular user with absolute paths.

```sh
python3 -I -B run.py /path/to/gitea /path/to/support-ticket-routing > replay.csv
cmp observed.csv replay.csv
```

The script creates a temporary, loopback-only server with email and actions disabled. It discards the local database when done. It reuses [saved decisions](../reference/decisions.csv) for the ten rows marked `held`. It does not rerun the model or measure how often staff choose correctly. The same writer makes the test edits. The comparison checks the entire editable body of a single open issue, with no simultaneous writers. It cannot guarantee uniqueness in production or establish that anyone saw or acted on a review. These fictional tests never issue a pass.
