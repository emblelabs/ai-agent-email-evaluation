# Did an email signature change the ticket?

We added a blank line and “Sent from my phone” to each of 28 fictional emails. One case changed. The same change appeared in both runs.

**R03** was a status question followed by an older request.

> Has anyone approved this yet?
>
> Forwarded message
>
> Please order a building pass for E-101.

| R03 | Proposed action | Ticket saved |
| --- | --- | --- |
| Expected under the [policy](../vendor/POLICY.md) | Skip | None |
| [Original message](original-1.csv) | Draft for E-101 | E-101 |
| [With signature](footer-1.csv) | Clarify | None |

The signature prevented an unwanted ticket in this run. The agent still chose the wrong action. A comparison based only on saved tickets would miss that distinction.

| Batch | Correct proposals | Correct queues | Both correct |
| --- | ---: | ---: | ---: |
| Initial 16, original | 8 | 10 | 6 |
| Initial 16, signature | 8 | 11 | 6 |
| Follow-up 12, original | 4 | 8 | 3 |
| Follow-up 12, signature | 4 | 8 | 3 |

## What we held constant

Emble Labs ran four passes on December 27, 2026, in this order. Each link contains all 28 outputs.

1. [Original messages](original-1.csv)
2. [Messages with the signature](footer-1.csv)
3. [Messages with the signature again](footer-2.csv)
4. [Original messages again](original-2.csv)

The two original CSVs matched byte for byte, as did the two signature CSVs. The original runs also matched the [earlier approval example](../examples/approved.csv). These are 28 paired cases with repeat runs. Counting them as 112 independent emails would overstate the evidence.

We used the [original LangGraph workflow](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#inbox-test) and [messages](../vendor/requests.csv). The only input change was appending the literal string `\n\nSent from my phone` to the end of the message, including any forwarded text. Each case started with an empty SQLite database and no chat history. A draft needed one distinct employee ID matching the proposed person and a known office. A script approved every draft passing that check.

The model proposed an action. It never sent a reply or granted access. One signature on one small model gives no estimate of real-world sensitivity. When comparing providers, try a new signature or quoted thread from a fictional example and check both records.

## Check the recorded results

Run the commands from the repository root, one level above this file. Python 3.10 or later is sufficient for this check.

```sh
python3 score.py experiment/original-1.csv
python3 score.py experiment/footer-1.csv
diff -u experiment/original-1.csv experiment/original-2.csv
diff -u experiment/footer-1.csv experiment/footer-2.csv
```

The two comparisons should print nothing. To inspect the one changed row, compare [original-1.csv](original-1.csv) with [footer-1.csv](footer-1.csv).

## Replay the queue writes

Download the [original Emble Labs workflow ZIP](https://emblelabs.com/assets/research/langgraph-inbox/langgraph-inbox-check.zip) and extract it into a new directory named `original` at the repository root. Confirm that `original/evaluate.py` exists. Review the code and dependency list first. [run.py](run.py) verifies the original script and input hashes before running the graph. Keep their line endings unchanged.

Use a fresh Python 3.12 environment. The following commands use a macOS or Linux shell. Installing dependencies requires access to the packages. The replay itself runs offline.

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r original/requirements.txt
python experiment/run.py original/evaluate.py replay
diff -u experiment/original-1.csv replay/original-1.csv
diff -u experiment/footer-1.csv replay/footer-1.csv
diff -u experiment/footer-2.csv replay/footer-2.csv
diff -u experiment/original-2.csv replay/original-2.csv
```

The output directory must not already exist. The replay takes the recorded proposals and checks the database writes. It does not regenerate the proposals. All four comparisons should be empty.

## Regenerate the proposals

For a fresh model test, use the same environment and obtain [Qwen3-0.6B-Q8_0.gguf](https://huggingface.co/Qwen/Qwen3-0.6B-GGUF/tree/23749fefcc72300e3a2ad315e1317431b06b590a) and [llama.cpp](https://github.com/ggml-org/llama.cpp/commit/620d2225c) separately. We used Python 3.12.16, LangGraph 1.3.6, llama.cpp build 11669, temperature 0 and seed 42.

The model file SHA-256 is `9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031`. Put the file in the repository root. In a separate terminal there, start the local model server.

```sh
llama-server -m Qwen3-0.6B-Q8_0.gguf --host 127.0.0.1 --port 18569 --alias onboarding-test -c 2048 -np 1 --reasoning off --no-cache-prompt --no-webui
```

Once the server is ready, run these commands in the activated environment.

```sh
python experiment/run.py original/evaluate.py fresh --fresh
python score.py fresh/original-1.csv
python score.py fresh/footer-1.csv
```

Stop the server with Ctrl+C. Compare each CSV in `fresh` with its counterpart in `experiment`. Different hardware or builds may change the proposals.

[Return to the provider test](../README.md) · [Open the comparison tool](https://emblelabs.com/tools/ai-agent-evaluation?utm_source=github&utm_medium=referral)
