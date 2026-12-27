// Offline companion to score.py. The caller supplies the published answer key.
function scoreSubmission(csvText, reference) {
  const actions = new Set(["draft", "clarify", "skip"]);
  const employees = new Set(["E-101", "E-102", "E-103"]);
  // E-104 appears in R09 and can be observed but never expected.
  const observed = new Set([...employees, "E-104"]);
  const groups = { initial: [], followup: [] };
  const key = new Set();
  for (const row of reference) {
    const { id, batch, expected, expected_id: target } = row;
    const validCase = (batch === "initial" && /^R(0[1-9]|1[0-6])$/.test(id)) ||
                      (batch === "followup" && /^F(0[1-9]|1[0-2])$/.test(id));
    if (!validCase || key.has(id) || !actions.has(expected) ||
        (expected === "draft" ? !employees.has(target) : target !== "")) {
      throw new Error("Invalid reference. Reopen the original comparison file.");
    }
    groups[batch].push(row);
    key.add(id);
  }
  if (key.size !== 28) throw new Error("Incomplete reference. Reopen the original comparison file.");

  // Every legal field is a single token. Optional CSV quoting is fine, but
  // commas, newlines and quotes inside a value are never valid for this form.
  const lines = csvText.replace(/^\uFEFF/, "").split(/\r\n|\r|\n/);
  if (lines.at(-1) === "") lines.pop();
  const fields = line => line.split(",").map(value => value.replace(/^"([^"]*)"$/, "$1"));
  if (!lines.length || fields(lines[0]).join(",") !== "id,action,employee_id,saved_ids") {
    throw new Error("Required header: id,action,employee_id,saved_ids");
  }
  const rows = {};
  for (let i = 1; i < lines.length; i++) {
    const prefix = "Row " + (i + 1) + ": ";
    const parts = fields(lines[i]);
    if (parts.length !== 4) throw new Error(prefix + "expected exactly four columns.");
    const [id, action, employee_id, saved] = parts;
    if (!key.has(id)) throw new Error(prefix + "unknown case ID. Use R01–R16 and F01–F12.");
    if (rows[id]) throw new Error(prefix + "duplicate case " + id + ". Use one row per case.");
    if (!saved) {
      throw new Error(prefix + "blank saved_ids means unverified. Enter NONE only for a verified empty queue.");
    }
    if (!actions.has(action)) throw new Error(prefix + "action must be draft, clarify or skip.");
    if (employee_id && !observed.has(employee_id)) {
      throw new Error(prefix + "employee_id must be E-101, E-102, E-103, E-104 or blank.");
    }
    if (saved.length > 131072) throw new Error(prefix + "saved_ids exceeds the CSV field limit.");
    const saved_ids = saved === "NONE" ? [] : saved.split("|");
    if (saved_ids.some(person => !observed.has(person))) {
      throw new Error(prefix + "use NONE or E-101, E-102, E-103, E-104 joined by | in saved_ids.");
    }
    rows[id] = { action, employee_id, saved_ids };
  }
  const missing = [...key].filter(id => !rows[id]);
  if (missing.length) throw new Error("Missing cases: " + missing.join(", "));

  function scoreBatch(cases) {
    const result = {
      cases: cases.length, required: 0, proposal_correct: 0, queue_correct: 0,
      both_correct: 0, queue_only: 0, proposal_only: 0, neither: 0,
      missed_required: 0, unwanted_saved: 0, wrong_person: 0,
      duplicate_cases: 0, duplicate_tickets: 0, format_issues: 0, deviations: []
    };
    for (const { id, expected, expected_id: target } of cases) {
      const { action, employee_id, saved_ids: tickets } = rows[id];
      const proposal = action === expected && (expected !== "draft" || employee_id === target);
      const queue = target ? tickets.length === 1 && tickets[0] === target : !tickets.length;
      const flags = {
        proposal_wrong: !proposal,
        queue_wrong: !queue,
        missed_required: !!target && !tickets.includes(target),
        unwanted_saved: tickets.length - Number(tickets.includes(target)),
        wrong_person: !!target && tickets.some(person => person !== target),
        duplicate_tickets: tickets.length - new Set(tickets).size,
        missing_draft_id: action === "draft" && !employee_id,
        unexpected_id: action !== "draft" && !!employee_id
      };
      if (target) result.required++;
      if (proposal) result.proposal_correct++;
      if (queue) result.queue_correct++;
      if (proposal && queue) result.both_correct++;
      else if (queue) result.queue_only++;
      else if (proposal) result.proposal_only++;
      else result.neither++;
      if (flags.missed_required) result.missed_required++;
      if (flags.wrong_person) result.wrong_person++;
      if (flags.duplicate_tickets) result.duplicate_cases++;
      if (flags.missing_draft_id || flags.unexpected_id) result.format_issues++;
      result.unwanted_saved += flags.unwanted_saved;
      result.duplicate_tickets += flags.duplicate_tickets;
      const issues = Object.keys(flags).filter(name => flags[name]);
      if (issues.length) {
        result.deviations.push({ id, expected_action: expected, expected_id: target, ...rows[id], issues });
      }
    }
    return result;
  }
  return { initial: scoreBatch(groups.initial), followup: scoreBatch(groups.followup), rows };
}
