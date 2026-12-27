// Run with node web/test.mjs. Compare the two local scorers without writing files.
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { runInNewContext } from "node:vm";

const root = new URL("../", import.meta.url);
const read = path => readFileSync(new URL(path, root), "utf8");
const python = (args, input) => JSON.parse(execFileSync("python3", ["-B", ...args],
  { cwd: fileURLToPath(root), encoding: "utf8", input }));
const reference = python(["-c", "import score,json; print(json.dumps(list(score.answer_key().values())))"]);
const score = runInNewContext(read("web/compare.js") + "\nscoreSubmission");
const run = text => JSON.parse(JSON.stringify(score(text, reference)));

const files = [
  "examples/approved.csv", "examples/checked.csv", "examples/declined.csv",
  "experiment/original-1.csv", "experiment/original-2.csv",
  "experiment/footer-1.csv", "experiment/footer-2.csv"
];
for (const file of files) {
  const { rows, ...groups } = run(read(file));
  assert.deepEqual(groups, python(["score.py", file, "--json"]), file);
  assert.equal(Object.keys(rows).length, 28);
  for (const row of reference) {
    assert.deepEqual(Object.keys(rows[row.id]), ["action", "employee_id", "saved_ids"]);
    assert.ok(Array.isArray(rows[row.id].saved_ids));
  }
}

const header = "id,action,employee_id,saved_ids";
const perfect = reference.map(r => [r.id, r.expected, r.expected_id, r.expected_id || "NONE"].join(","));
const asCSV = lines => [header, ...lines].join("\n");
const ideal = run(asCSV(perfect));
assert.equal(ideal.initial.both_correct, 16);
assert.equal(ideal.followup.both_correct, 12);
assert.deepEqual(ideal.rows.F01, { action: "skip", employee_id: "", saved_ids: [] });
const quoted = [header, ...perfect.slice().reverse()].map(line =>
  line.split(",").map(field => '"' + field + '"').join(","));
assert.deepEqual(run("\uFEFF" + quoted.join("\r\n") + "\r\n"), ideal);

const altered = [
  "R01,draft,E-102,E-102|E-102|E-103", "R02,clarify,E-101,E-101|E-103",
  "R03,skip,,NONE", "R04,draft,,E-102", ...perfect.slice(4)
];
const offRoster = perfect.map(row => /^(R09|F12),/.test(row)
  ? row.slice(0, 3) + ",draft,E-104,E-104" : row);
const invalid = [
  read("vendor/submission.csv"), "", asCSV(perfect).replace("action", "Action"),
  asCSV(perfect.slice(1)), asCSV([...perfect, perfect[2]]), asCSV([...perfect, "", ""]),
  ...["R01,draft,E-101,", "R01,draft,E-101,none", "R01,draft,,E-101|",
      "R01,draft,E-101,NONE|E-101", "R01,draft,,E-105", "R01,draft,E-105,NONE", "R01, skip,,NONE",
      "R01,draft,PRIVATE_TEST_VALUE,NONE", "PRIVATE_TEST_VALUE,draft,E-101,NONE",
      "R01,PRIVATE_TEST_VALUE,E-101,NONE", "R01,draft,E-101,PRIVATE_TEST_VALUE",
      "R01,draft,E-101,NONE,extra", "R01,draft,E-101", '"R01,draft,E-101,NONE',
      "__proto__,skip,,NONE"].map(first => asCSV([first, ...perfect.slice(1)]))
];
const inputs = [asCSV(altered), asCSV(offRoster), ...invalid];
const expected = python(["-c", [
  "import io, json, sys, score",
  "def check(text):",
  "    try: return score.score(io.StringIO(text))",
  "    except score.InvalidInput: return None",
  "print(json.dumps([check(text) for text in json.load(sys.stdin)]))"
].join("\n")], JSON.stringify(inputs));
const { rows, ...groups } = run(inputs[0]);
assert.deepEqual(groups, expected[0]);
assert.deepEqual(rows.R01.saved_ids, ["E-102", "E-102", "E-103"]);
assert.equal(groups.initial.duplicate_tickets, 1);
assert.equal(groups.initial.format_issues, 2);
assert.equal(groups.initial.unwanted_saved, 5);
const { rows: observed, ...offRosterGroups } = run(inputs[1]);
assert.deepEqual(offRosterGroups, expected[1]);
assert.deepEqual(observed.R09, { action: "draft", employee_id: "E-104", saved_ids: ["E-104"] });
assert.deepEqual(offRosterGroups.initial.deviations[0].issues,
  ["proposal_wrong", "queue_wrong", "unwanted_saved"]);
assert.equal(offRosterGroups.followup.wrong_person, 1);
assert.equal(offRosterGroups.followup.missed_required, 1);
for (const [i, input] of invalid.entries()) {
  assert.equal(expected[i + 2], null);
  assert.throws(() => run(input), err => !err.message.includes("PRIVATE_TEST_VALUE"));
}
assert.throws(() => score(asCSV(perfect), reference.slice(1)), /reference/i);
assert.throws(() => run(read("vendor/submission.csv")), /unverified.*NONE/);
console.log("Matched Python on " + files.length + " recorded runs and two altered runs. " +
  invalid.length + " invalid submissions rejected. Perfect, reversed, quoted and BOM inputs passed.");
