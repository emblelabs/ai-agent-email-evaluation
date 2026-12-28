# What employee data reaches an AI agent when the email is masked?

**In our 28 fictional emails, masking the message alone left all three employee IDs in every model request.** The system instructions listed the whole roster. The rules for formatting the reply listed the IDs again.

[See three complete requests before and after masking](examples.json) · [Check all 28 cases](counts.csv) · [Read the original task](../vendor/POLICY.md)

## Ask to see the whole request

In R14 the sender asks for a pass for Theo King but supplies E-101, which belongs to Mira Chen. A reviewer needs to see the mismatch. Here's what changes in the three versions of the same request.

| Version | What the email says | What else the model service receives |
| --- | --- | --- |
| Original | Theo King, E-101 | All three names and IDs, including Jules Tan, who has no role here |
| Mask the email | [name], [id] | The full roster and all three IDs. The link between the name and ID is lost. |
| Limit all fields | person-R14-A, ID-R14-B | A is in North. The ID belongs to B in South. A draft is unavailable pending review. |

Emble Labs reconstructed the request bodies from the published experiment. In each request we counted a roster member once if their original name, part of their name or ID appeared anywhere. A person appearing across 28 requests counts 28 times.

| Where an original name or ID appeared | Original | Email masked | All fields limited |
| --- | ---: | ---: | ---: |
| System instructions | 84 | 84 | 0 |
| Email text | 34 | 0 | 0 |
| Allowed IDs in the reply format | 84 | 84 | 0 |
| Whole request, counting overlaps once | 84 | 84 | 0 |

Of the 84 roster entries, 50 concerned people absent from the corresponding email. We kept the 34 references under request-specific labels. We also kept the office information needed to review a conflict. In R09 a new hire has an unrecognized ID. In F07 the number 102 identifies a locker. Neither qualifies as an employee ID for a draft.

## What would staff have to review?

We tried an additional restriction. Allow a draft only for one person with an explicit known ID, a known office and no competing office in the email.

* All nine intended recipients appeared by ID in the original requests. **Only five of the nine expected drafts remained possible** under the stricter rule. R04 corrected an ID, R15 and F12 mentioned a second person, and F09 corrected an office. [Follow F12 into the staff review queue](../held/README.md) to see how the original request can be recovered. Route these to a person. This cost comes from restricting drafts, separate from replacing names.
* Nine emails that should have been skipped or clarified still allowed a draft. For example, R06 includes a valid ID but asks to cancel. A valid reply format cannot decide intent.

For a supplier demo, ask to inspect the complete input for R14, then ask what happens if an ID from another request comes back. The [local reply check](audit.py) refuses mismatched labels, extra fields and repeated keys. A draft that passes still needs human review.

## Reproduce it offline

Use Python 3.10 or later in this directory of the repository. Keep [requests.csv](../vendor/requests.csv) and [decisions.csv](../reference/decisions.csv) in their original folders. The expected decisions are used only to score eligibility after the inputs have been prepared.

```sh
python3 -I -B audit.py R14
python3 -I -B audit.py > rebuilt.csv
cmp rebuilt.csv counts.csv
python3 -B -m unittest test_audit
```

To verify the [blank request template](request.json), save the [public experiment ZIP](https://emblelabs.com/assets/research/langgraph-inbox/langgraph-inbox-check.zip) as `original.zip`. The [reader](capture.py) checks the archive, script and messages, then reads the original Python syntax as data. It never executes the archived program.

```sh
python3 -I -B capture.py original.zip > rebuilt.json
cmp rebuilt.json request.json
```

**Limits.** This is a static reconstruction using fictional records. The original experiment used a local model. We did not run inference, transmit requests, test a real inbox or measure accuracy here. The reply format is part of the request sent to the service. How a service uses it internally may vary. This example recognizes only the exact names and ID formats in the frozen input. Offices, wording and case labels can still identify someone in context. The labels are predictable and the public examples are easy to match. Never use this exercise to anonymize real employee data.

[See Emble Labs’ inbox experiment](https://emblelabs.com/enterprise-ai-agents?utm_source=github&utm_medium=referral#inbox-test) · [Discuss a pilot](https://emblelabs.com/book?utm_source=github&utm_medium=referral)
