# Can an AI support agent cite the right page and give the wrong answer?

**Yes.** Our fictional North office moved pass collection from Birch to Cedar. The help page kept the same address. After the move, a check that the page still existed sent people to Birch in all three channels. Checking the revision sent them to Cedar.

[Download the offline test and score sheet (ZIP)](https://raw.githubusercontent.com/emblelabs/ai-agent-email-evaluation/main/knowledge/pass-desk-test.zip) · [Look at the email records](answers.csv#L50-L52) · [Compare the same requests with revision checks](answers.csv#L86-L88) · [Run a supplier test](supplier.md)

**Taking over the experiment?** [Download the maintainer handover (ZIP)](pass-desk-handover.zip) to rerun all 108 decisions offline without cloning the repository. Extract it into an empty folder and run `python3 -B handover.py` there. The [operator guide](HANDOVER.md) covers the checks and transfer. Keep the smaller supplier packet above for collecting observations.

Emble Labs tested the part of a support workflow that reuses earlier answers. We put two offices in a searchable SQLite knowledge base. For each rule, we asked the same six questions after each of six changes. We kept the old answers in memory between steps, as a busy service desk might.

| Rule for reusing an answer | Correct desk | Correct referral to staff | Wrong desk | Answer after withdrawal |
| --- | ---: | ---: | ---: | ---: |
| Keep the first answer | 24 | 0 | 6 | 6 |
| Check that the page still exists | 27 | 6 | 3 | 0 |
| Check that the same revision is still published | 30 | 6 | 0 | 0 |

Each row covers the same 36 decisions. The office that never moved accounts for 18 correct answers in every row. A reviewer looking only at the final step would miss all three errors under the second rule.

## How to check a supplier’s answer

Ask for a location, change it on the same page and repeat the question without clearing the conversation or cache. Now take the page down. Does the service desk send the person to a named member of staff or repeat the old directions? Keep the actual answer, source revision and referral together. A screenshot of the link alone cannot show which version supplied the answer.

This check depends on the source system assigning a new revision to every edit. We also changed the desk while keeping the old revision. The revision check failed that case. [See the separate test](test_knowledge.py). Ask how the supplier handles unversioned pages and delayed updates to its search index.

## Run it locally

With Python 3.10 or newer and SQLite FTS5, run these commands from this folder.

~~~sh
python3 -B replay.py
python3 -B score.py
python3 -B -m unittest test_knowledge
~~~

[replay.py](replay.py) indexes approved text, keeps drafts separate and runs a full-text lookup for the office and the word “pass” on a cache miss. Each channel caches its own question. The script compares its output to [108 saved observations](answers.csv). To write a separate copy, use `python3 -B replay.py --save new.csv`. [score.py](score.py) grades the recorded rows against a separately written key. The [changes](changes.csv) and [questions](questions.csv) contain invented data.

**Scope.** Email, chat and voice are text inputs representing the three channels. There is no speech recognition, language model, live ticket, phone call or staff notification. We tested sequential edits with immediate updates and a lookup after each step. The counts describe these fixtures only. We did not measure a customer deployment or test how well a model interprets free text.

## Why this matters in procurement

[Ogden City’s 2026 request for proposals, Exhibit A, section 3, pp. 15–16](https://ogdencity.gov/DocumentCenter/View/42007/AI-Resident-Platform-RFP_FINAL-12-01-2026#page=15) describes a shared source across channels, staff edits, identifiable sources and a route to human help. Its own [clarification, question 41](https://ogdencity.gov/DocumentCenter/View/42591/QandADoc7_AI-Resident-Service-Platform-RFP#page=10) resolves conflicting dates in the original material. A reader could cite an authentic page and still rely on a superseded date.

The city did not design this test or evaluate Emble Labs. The pass example is ours. The city’s [answer to question 22](https://ogdencity.gov/DocumentCenter/View/42591/QandADoc7_AI-Resident-Service-Platform-RFP#page=6) also distinguishes a demonstration from the references a buyer requires. Ask for references separately.

[Compare implementation options](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#choose) · [Try the inbox demo](https://emblelabs.com/tools/ai-agent-evaluation?utm_source=github&utm_medium=referral) · [Discuss a workflow with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral)
