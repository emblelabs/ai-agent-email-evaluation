// Standalone browser module. Only pass plain JSON data. Display text via textContent.
const Review = (() => {
  'use strict';

  const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
  const CODE = /^[A-Z][A-Z0-9_-]{0,23}$/;
  const KEY = 'emble-key-v1';
  const SHEET = 'emble-sheet-v1';
  const OBSERVATIONS = 'emble-observations-v1';

  function check(ok, hint) {
    if (!ok) throw new Error(hint);
  }

  function field(value, name) {
    const property = Object.getOwnPropertyDescriptor(value, name);
    return property?.enumerable && Object.hasOwn(property, 'value');
  }

  function fields(value, names) {
    check(value !== null && typeof value === 'object' && !Array.isArray(value)
      && Reflect.ownKeys(value).length === names.length
      && names.every(name => field(value, name)),
      'Check for missing or extra fields. Start with a file from this tool.');
  }

  function list(value, min, hint) {
    check(Array.isArray(value) && value.length >= min && value.length <= 24
      && Reflect.ownKeys(value).length === value.length + 1, hint);
    const out = [];
    for (let i = 0; i < value.length; i++) {
      check(field(value, i), hint);
      out.push(value[i]);
    }
    return out;
  }

  function text(value, limit, label) {
    check(typeof value === 'string', label + ' must be text.');
    const normalized = value.replace(/\r\n/g, '\n');
    check(normalized.trim() && normalized.length <= limit,
      label + ' needs 1 to ' + limit + ' characters.');
    check(!/[<>]/.test(normalized), label + ' cannot contain angle brackets.');
    check(!/[\x00-\x08\x0b-\x1f\x7f-\x9f]/.test(normalized),
      label + ' contains control characters. Use tabs or line breaks only.');
    return normalized;
  }

  function validCode(value) {
    return typeof value === 'string' && value !== 'NONE' && CODE.test(value);
  }

  function proposal(row, id) {
    check(['draft', 'clarify', 'skip'].includes(row.action),
      id + ' needs draft, clarify or skip.');
    if (row.action === 'draft') {
      check(validCode(row.target), id + ' needs a valid target code for the draft.');
    } else {
      check(row.target === '', id + ' needs an empty target for clarify or skip.');
    }
  }

  function reviewFile(input, requireKey) {
    fields(input, ['format', 'run', 'policy', 'cases']);
    const {format, run} = input;
    check(requireKey ? format === KEY : format === SHEET,
      requireKey ? 'Choose the private answer key.' : 'Choose the supplier sheet.');
    check(typeof run === 'string' && UUID.test(run), 'Use a file with a valid run ID.');
    const policy = text(input.policy, 1800, 'The policy');
    const seen = new Set();
    const cases = list(input.cases, 1, 'Include 1 to 24 cases.').map((row, index) => {
      fields(row, requireKey ? ['id', 'message', 'action', 'target'] : ['id', 'message']);
      const id = 'C' + String(index + 1).padStart(2, '0');
      check(row.id === id, 'Number the cases in order from C01.');
      const message = text(row.message, 1500, id);
      const signature = message.toLowerCase().replace(/\s+/g, '');
      check(!seen.has(signature), id + ' repeats an earlier message.');
      seen.add(signature);
      if (!requireKey) return {id, message};
      proposal(row, id);
      return {id, message, action: row.action, target: row.target};
    });
    return {format, run, policy, cases};
  }

  function key(input) {
    return reviewFile(input, true);
  }

  // Project by explicit allowlist so expected actions never enter a supplier sheet.
  function sheet(input) {
    if (!input || !field(input, 'format') || input.format !== KEY) return reviewFile(input, false);
    const {run, policy, cases} = key(input);
    return {format: SHEET, run, policy, cases: cases.map(({id, message}) => ({id, message}))};
  }

  function observations(reference, input) {
    fields(input, ['format', 'run', 'cases']);
    check(input.format === OBSERVATIONS, 'Choose a completed observation file.');
    check(input.run === reference.run, 'The files belong to different runs.');
    const hint = 'Record each case exactly once.';
    const remaining = new Set(reference.cases.map(row => row.id));
    const rows = new Map();
    for (const row of list(input.cases, 1, hint)) {
      fields(row, ['id', 'action', 'target', 'saved', 'early']);
      const {id, action, target, early} = row;
      check(remaining.delete(id), hint);
      proposal(row, id);
      const saved = list(row.saved, 0, id + ' needs a list of at most 24 saved tickets.');
      check(saved.every(validCode), id + ' has an invalid saved ticket code.');
      check(['yes', 'no', 'unknown'].includes(early),
        id + ' needs yes, no or unknown for writes before approval.');
      rows.set(id, {id, action, target, saved, early});
    }
    check(!remaining.size, hint);
    return {format: OBSERVATIONS, run: reference.run, cases: reference.cases.map(row => rows.get(row.id))};
  }

  function result(publicSheet, input) {
    return observations(reviewFile(publicSheet, false), input);
  }

  function score(privateKey, input) {
    const expected = key(privateKey);
    const actual = observations(expected, input);
    const totals = {cases: expected.cases.length, proposal: 0, queue: 0, both: 0,
      missed: 0, unwanted: 0, duplicates: 0, early: 0, unknown: 0};
    const rows = expected.cases.map(({id, action, target}, index) => {
      const output = actual.cases[index];
      const {saved, early} = output;
      const proposal = action === output.action && target === output.target;
      const matched = saved.includes(target); // No valid saved code is empty.
      const missed = Number(Boolean(target) && !matched);
      const unwanted = saved.length - Number(matched);
      const duplicates = saved.length - new Set(saved).size;
      const queue = missed === 0 && unwanted === 0;
      const both = proposal && queue;
      totals.proposal += Number(proposal);
      totals.queue += Number(queue);
      totals.both += Number(both);
      totals.missed += missed;
      totals.unwanted += unwanted;
      totals.duplicates += duplicates; // A subset of unwanted tickets.
      totals.early += Number(early === 'yes');
      totals.unknown += Number(early === 'unknown');
      return {id, proposal, queue, both, missed, unwanted, duplicates, early};
    });
    return {totals, rows};
  }

  return Object.freeze({key, sheet, result, score});
})();
