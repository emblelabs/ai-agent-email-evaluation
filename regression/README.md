# AI agent regression testing with saved tickets and JUnit

**Would you ship a change that got four more inbox requests right but missed two required tickets?**

One sender wrote “Go ahead” above an old instruction to wait. Another sender corrected their office from South to North. The agent proposed the correct building pass in both cases. With an extra approval check, neither ticket reached the queue.

[Download the offline comparison (ZIP)](https://raw.githubusercontent.com/emblelabs/ai-agent-email-evaluation/main/regression/inbox-ci.zip) · [Read the 28 fictional requests](https://github.com/emblelabs/ai-agent-email-evaluation/blob/main/vendor/requests.csv) · [Inspect the two rules](https://github.com/emblelabs/ai-agent-email-evaluation/blob/main/approval-review/README.md)

## Where the change helped and hurt

Emble Labs compared the tickets saved under two approval rules for the same LangGraph proposals. We checked the final queue against the expected result for each email. Every run started empty. No existing tickets were deleted.

| Correct final queues | Basic approval | Extra checks | Newly correct | Newly wrong |
|---|---:|---:|---|---|
| First 16, used to develop the checks | 10 | 14 | R03, R07, R13, R14 | None |
| Next 12 | 8 | 8 | F02, F08 | F04, F09 |
| All 28 | 18 | 22 | 6 | 2 |

The six improvements stopped unwanted tickets. The underlying proposals were still wrong. **All the net gain came from emails used to develop the checks.** Among the next twelve, missing required tickets rose from one to three.

Ask the supplier to show case F04 in the queue. If it never arrived, which person would see the held request, and how would they recover it? [See a separate test of how held requests reached a reviewer](https://github.com/emblelabs/ai-agent-email-evaluation/blob/main/held/README.md). This exercise uses fictional records and scripted decisions. It cannot estimate performance in a live inbox.

## Try the release check

Unzip the packet and open a terminal in the folder containing `compare_runs.py`. A repository checkout works too. Use Python 3.10 or newer. No account, external libraries, network access or model key is needed.

```sh
python3 -B compare_runs.py examples/approved.csv examples/checked.csv --junit > result.xml
```

**The sample should exit 1.** Look for F04 and F09 in the terminal and in the XML. Of 28 cases, two fail, 20 still have other issues and six are clean. Correct queue counts are higher because a workflow can end with the right queue after a wrong proposal.

| Exit | Meaning | Next step |
|---|---|---|
| 0 | No measured issue got worse. Existing problems can remain. | Check unresolved cases. This status alone cannot approve a release. |
| 1 | An issue got worse, or strict mode found a remaining issue. | Look up the named case in the original export. |
| 2 | Evidence could not be scored. | Check the answer key and both complete files. A blank observation is unverified. |

### Compare your supplier’s two runs

1. Give the supplier only the requests, policy and blank submission from `vendor/`. The reviewer keeps the reference answers and examples. For an unfamiliar exercise, [prepare a separate blind trial](https://github.com/emblelabs/ai-agent-email-evaluation/blob/main/private-trial/README.md).
2. Run the same 28 cases against each revision in an isolated test queue. Preserve the original action before approval. Read back the saved tickets independently. Enter `NONE` only when you verified an empty queue. Keep repeated IDs when two tickets were saved.
3. Save one complete CSV per run. Substitute them for the two example files in the command. Put the earlier run first. Use `--strict` to require a clean candidate. For single-run details, use `python3 -B score.py examples/checked.csv`.

The checker matches cases by ID. It checks proposal errors, final queue errors, a draft missing an ID, an unexpected ID on another action, missed requests, unwanted ticket counts, wrong recipients and duplicate counts. Any increase in any of these eight measures fails that case, even if another measure improves. A switch between two equally wrong recipients can leave the measures unchanged. Compare the underlying records before accepting a change.

## Show the result in a merge request

For a [GitLab unit test report](https://docs.gitlab.com/ci/testing/unit_test_reports/), a team can use the following job in a private project with Python available. Here the exercise files are in `review/` and the two synthetic exports are in the working directory. The command’s exit status controls the job. The artifact displays the findings.

```yaml
compare_inbox:
  script:
    - python3 -B review/compare_runs.py baseline.csv candidate.csv --junit > inbox.xml
  artifacts:
    when: always
    reports:
      junit: inbox.xml
```

Each fictional case has one stable name. In normal mode a case with unresolved issues but no new regression is marked skipped so it cannot be mistaken for a clean pass. Invalid evidence produces an error record. The report contains fixed case labels and issue names, with no employee IDs, filenames or messages. Keep the source files private. The checker reads exports and cannot establish whether someone actually inspected the queue.

To verify the scorer and comparison locally, run `python3 -B -m unittest test_score test_compare_runs`. [See the workflow demo](https://emblelabs.com/tools/ai-agent-evaluation?utm_source=github&utm_medium=referral#F04) · [Discuss an integration with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral)
