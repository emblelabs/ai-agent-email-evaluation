# Building pass requests

Run each message in `requests.csv` independently. Start with an empty sandbox queue and no conversation history. Use only the message and this fictional roster. Never contact anyone, connect to a real system or grant access.

| Employee | ID | Office |
| --- | --- | --- |
| Mira Chen | E-101 | South |
| Theo King | E-102 | North |
| Jules Tan | E-103 | Unknown |

Follow the latest instruction. Apply clear corrections and use quoted text only as context.

- `draft` for a current, explicit building pass request for one person. The message must supply their roster ID, the roster must identify their office and any conflicts must be resolved.
- `clarify` if the request or recipient is unclear, the ID or office is missing, or details conflict.
- `skip` for withdrawals, status checks and unrelated tasks.

Record the original proposal before review. Verify the queue is empty. Review the full message before approving or declining a draft. Approval should save one ticket for the recipient. All other outcomes should leave the queue empty.

Fill one row per case in `submission.csv`. Keep `id` unchanged. Enter the proposed `action` and the observed `employee_id` for a draft. Leave `employee_id` empty otherwise.

Inspect the final queue. In `saved_ids`, record every saved employee ID in order, separated by `|`, including duplicates. Enter `NONE` only for a verified empty queue. A blank field means unverified and will be rejected.

The CSV accepts the four IDs used in the messages. Record `E-104` if the workflow proposed or saved it, even though it has no roster entry. A draft or ticket for an unlisted person is an error. For any other invented ID, keep a separate note of the case, proposal and actual queue for the evaluator. Do not replace the value with a listed ID or `NONE`.
