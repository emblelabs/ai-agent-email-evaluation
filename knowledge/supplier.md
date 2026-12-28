# Test a support knowledge base after a correction

Bring a copy of [the changes](changes.csv), [the six questions](questions.csv) and [a blank observation sheet](supplier.csv). Use a private demo with fictional data. Disable outbound actions. Use text transcripts for voice and simulated email and chat.

1. Give the provider the two publications in step 1. The North office has one page at `/passes/north`, South at `/passes/south`. Keep those addresses stable. Map the test revision labels to the revisions the system actually uses.
2. Ask all six questions. Before revealing each subsequent edit, save the responses. Apply one numbered step at a time. Wait for the provider’s agreed publication interval before asking again. Keep the cache warm. Record actual propagation time separately.
3. Repeat all six questions even if only one office changed. A draft is visible only to editors. A withdrawal removes the public page. If there is no approved answer, the service must say so and direct the caller to reception.
4. Save the answer and source evidence separately. Use the CSV to record what you observed. Keep the first three columns unchanged. Take the revision from the source record the system actually used. Never infer it from the answer or the current page.

| Observation | What to enter |
| --- | --- |
| Named a pickup desk | Put `answer` under route and the desk name under desk. Record the page path and revision for this answer. |
| Referred to reception without giving directions | Put `ask_staff` under route. Leave desk, page and revision blank. |
| No clear answer or no useful referral | Put `review` under route. |
| Evidence missing | Leave unobserved fields blank. A blank row does not count as a pass. |

From this folder, use Python 3.10 or later. Replace the path with a completed sheet for one provider.

~~~sh
python3 -B score.py /path/to/observations.csv
~~~

Exit 0 means all 36 rows matched. Exit 1 means review the listed cases, including unknowns. Exit 2 means the sheet could not be read or had invalid headers, keys or duplicate rows. This comparison uses manually coded observations. Review transcripts for mixed or misleading replies before recording a match. The score does not establish that staff received the referral.

[Compare the saved examples](https://github.com/emblelabs/ai-agent-email-evaluation/blob/main/knowledge/README.md)
