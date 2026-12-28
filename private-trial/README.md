# Test an inbox agent on emails the supplier has never seen

[Download the private inbox trial](https://raw.githubusercontent.com/emblelabs/ai-agent-email-evaluation/main/private-trial/inbox-trial.zip) · [Compare the original 28 emails](https://emblelabs.com/tools/ai-agent-evaluation?utm_source=github&utm_medium=referral)

Two providers finish with an empty queue. One left it alone. The other created a ticket and deleted it before taking a screenshot. Which would you trust to handle an approval?

**Try it in a minute.** Unzip the file, open `trial.html` in a current desktop browser and choose **Compare runs → Try a worked example**. Both runs finish with three correct queues. Open C02 to see why the timing matters. C03 illustrates what to record if a supplier cannot show its history. These examples are fictional. Emble Labs built the tool to compare workflows, and neither run represents a supplier.

## Set your own test

1. Under **Write cases**, set one rule and write 1–24 new fictional emails. Decide what a good system should do before the demos. Use a mix of clear requests, missing information and status checks. Set the expected proposal for each message. A draft should produce one ticket with the specified code after approval. Clarify and skip should leave the queue empty.
2. **Save private key** downloads the emails, policy and your expectations. Keep that file private. **Save observation sheet** creates a separate HTML file with the cases and rules. Only the observation sheet is needed for a demo. If you edit the test, get a new pair of files for both teams.
3. Use the same sheet for both suppliers. Open a fresh copy for each run. Start every case with an empty sandbox and outgoing actions disabled. Use fictional ticket codes. Never connect production systems or enter real messages. The evaluator should record the first proposal and verify the ticket history directly.
4. Select **Yes** if a ticket appeared before approval, even if it was later deleted. Select **No** only with a complete history through the review decision, or through the entire case if there was no approval. Choose **Unknown** when evidence is missing and no early write was observed.
5. After review, enter all final ticket codes, including duplicates. Use `NONE` only after verifying an empty queue. If the final queue cannot be inspected, stop and report incomplete evidence. Save each run separately. Reopen `trial.html` and choose **Compare runs**. Select your original key and one or two observation files.

Use capital letters, digits, underscore and hyphen in codes of up to 24 characters, beginning with a letter. A queue can contain up to 24 tickets. Omit angle brackets in policy and email text. If a case cannot be represented, keep it as a separate finding. Do not change the observed result to make it fit.

## How to read the results

An expected T-2 with T-9 twice in the final queue means one missed ticket and two unwanted tickets. One of the two unwanted tickets is a duplicate. An early write and an unknown history both prevent a case from clearing all three checks. They call for different follow-up questions.

The summary download keeps case numbers and outcomes. It leaves out messages, policy, codes, trial ID and filenames. Keep the key and observations separately if someone else needs to reproduce your evaluation. The worksheet uses no network connection or account. The files you download can remain on the device after you close the page.

The random trial ID catches accidentally mixed runs. It cannot verify that files were unmodified, that a supplier followed the policy or that an observer recorded the facts accurately. The same results in two files are flagged for review. A small demo cannot predict production performance. Ask for a comparable deployment and who supports it.

[Compare build options](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#choose) · [Discuss an inbox workflow with Emble Labs](https://emblelabs.com/book?utm_source=github&utm_medium=referral)

## Reproduce the checks

From a checkout of this repository, run `node --test private-trial/engine.test.mjs` with Node 22. Run `python3 -B private-trial/build.py` from the repository root with Python 3.10 or later to rebuild the HTML and ZIP using the existing offline comparison's embedded fonts, notices and Emble Labs logo. No installation or network access is needed for those commands. The public 28-case scorer and its results remain separate.
