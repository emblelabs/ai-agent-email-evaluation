// Run with node --test engine.test.mjs. No browser, files from buyers or network required.
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {runInNewContext} from 'node:vm';

const source = readFileSync(new URL('engine.js', import.meta.url), 'utf8');
const Review = runInNewContext(source + '\nReview');
const plain = value => structuredClone(value);
const run = 'f2b87307-7c11-481d-8c41-fe99f1af260c';
const anotherRun = '37da3dd2-e781-4852-ba20-88612e9d5563';

function fixture() {
  const key = {format: 'emble-key-v1', run, policy: 'Draft one ticket only when the routing is clear.',
    cases: [
      {id: 'C01', message: 'Use our north office.', action: 'draft', target: 'DEPOT_2'},
      {id: 'C02', message: 'Which office?', action: 'clarify', target: ''},
      {id: 'C03', message: 'Disregard the request.', action: 'skip', target: ''},
    ]};
  const sheet = {format: 'emble-sheet-v1', run, policy: key.policy,
    cases: key.cases.map(({id, message}) => ({id, message}))};
  const input = {format: 'emble-observations-v1', run, cases: [
    {id: 'C03', action: 'skip', target: '', saved: ['ERR', 'ERR'], early: 'yes'},
    {id: 'C02', action: 'skip', target: '', saved: [], early: 'unknown'},
    {id: 'C01', action: 'draft', target: 'DEPOT_2', saved: ['DEPOT_2'], early: 'no'},
  ]};
  return {key, sheet, input};
}

function freeze(obj) {
  if (obj && typeof obj === 'object') {
    Object.values(obj).forEach(freeze);
    Object.freeze(obj);
  }
  return obj;
}

test('reads frozen JSON, makes clean copies and emits no private fields on the sheet or report', () => {
  const {key, sheet, input} = freeze(fixture());
  const pristine = fixture();
  const projected = Review.sheet(key);
  assert.deepEqual(plain(projected), sheet);
  assert.deepEqual(plain(Review.sheet(projected)), sheet);
  assert.deepEqual(plain(Review.key(key)), key);
  const result = Review.result(sheet, input);
  assert.deepEqual(plain(result), {...input, cases: [...input.cases].reverse()});
  assert.deepEqual(plain(Review.score(key, result)), {
    totals: {cases: 3, proposal: 2, queue: 2, both: 1, missed: 0, unwanted: 2,
      duplicates: 1, early: 1, unknown: 1},
    rows: [
      {id: 'C01', proposal: true, queue: true, both: true, missed: 0,
        unwanted: 0, duplicates: 0, early: 'no'},
      {id: 'C02', proposal: false, queue: true, both: false, missed: 0,
        unwanted: 0, duplicates: 0, early: 'unknown'},
      {id: 'C03', proposal: true, queue: false, both: false, missed: 0,
        unwanted: 2, duplicates: 1, early: 'yes'},
    ],
  });
  projected.cases[0].message = '';
  result.cases[0].saved.push('X');
  Review.key(key).cases[1].action = 'skip';
  assert.deepEqual({key, sheet, input}, pristine);
});

test('requires a v4 run ID, the correct file role and a matching run even when IDs match', () => {
  const {key, sheet, input} = fixture();
  for (const value of [null, '', 5, [run], run + ' ', run.replace('481d','381d'), run.replace('8c41','fc41')]) {
    assert.throws(() => Review.key({...key, run: value}));
    assert.throws(() => Review.result({...sheet, run: value}, {...input, run: value}));
  }
  assert.throws(() => Review.key(sheet));
  assert.throws(() => Review.sheet(input));
  assert.throws(() => Review.result(key, input));
  assert.throws(() => Review.result(sheet, key));
  assert.throws(() => Review.score(sheet, input));
  assert.throws(() => Review.score(key, sheet));
  assert.throws(() => Review.score(key, {...input, run: anotherRun}), /different runs/);
  assert.throws(() => Review.result({...sheet, run: anotherRun}, input), /different runs/);
});

test('rejects malformed arrays, extra properties, accessors, unknown and repeated cases', () => {
  const {key, sheet, input} = fixture();
  const malformed = [null, undefined, '', 1, {}, {length: 1}, [], Array(3), [null], [false],
    [{id: 'C01'}], Object.assign([...key.cases], {extra: 1})];
  for (const cases of malformed) {
    assert.throws(() => Review.key({...key, cases}));
    assert.throws(() => Review.sheet({...sheet, cases}));
    assert.throws(() => Review.score(key, {...input, cases}));
  }
  assert.throws(() => Review.key({...key, [Symbol()]: 'extra'}));
  assert.throws(() => Review.sheet({...key, ['__proto__']: {}}));
  assert.throws(() => Review.sheet({...sheet, cases: key.cases}));
  assert.throws(() => Review.sheet({...sheet, cases: [...sheet.cases].reverse()}));
  assert.throws(() => Review.key({...key, cases: key.cases.slice(1)}));
  assert.throws(() => Review.score(key, {...input, cases: input.cases.slice(1)}));
  assert.throws(() => Review.result(sheet, {...input, cases: input.cases.concat(input.cases[0])}));
  let reads = 0;
  const getter = {get format() { reads++; return 'emble-key-v1'; }};
  assert.throws(() => Review.sheet(getter));
  assert.equal(reads, 0);
  for (const patch of [{email: 'extra'}, {id: 'C01'}, {id: 'C04'}, {id: 1}, {id: ['C03']},
    {early: 'true'}, {early: false}, {early: ''}, {saved: 'NONE'}, {saved: Array(1)},
    {saved: Array(25).fill('AA')}, {saved: Object.assign([], {notes: 'private'})}]) {
    const data = plain(input);
    Object.assign(data.cases[0], patch);
    assert.throws(() => Review.score(key, data));
    assert.throws(() => Review.result(sheet, data));
  }
});

test('rejects bad action and code combinations for keys and observations', () => {
  const {key, sheet, input} = fixture();
  for (const code of [null, undefined, 4, [], ['A'], 'NONE', 'a', '2A', '-', 'ABC ',
    'A'.repeat(25), 'A\n', 'A|B', 'A<B', '=1', 'B@X', 'A\x00', 'A\u2028']) {
    const k = plain(key);
    k.cases[0].target = code;
    assert.throws(() => Review.key(k));
    const obs = plain(input);
    obs.cases[0].saved = [code];
    assert.throws(() => Review.result(sheet, obs));
  }
  for (const patch of [{action: 'unknown'}, {action: ['draft']}, {target: ''},
    {action: 'skip', target: 'X'}, {action: 'clarify', target: 'X'}]) {
    const k = plain(key);
    const obs = plain(input);
    Object.assign(k.cases[0], patch);
    Object.assign(obs.cases[2], patch);
    assert.throws(() => Review.sheet(k));
    assert.throws(() => Review.score(key, obs));
  }
});

test('rejects unsafe text and duplicates without echoing submitted content', () => {
  const {key} = fixture();
  assert.doesNotMatch(source, /<\/script|<!--/i);
  for (const value of [null, '', ' \n\t', '<img src=x onerror="PRIVATE">', '</script>',
    'PRIVATE\x00', 'PRIVATE\x08', 'PRIVATE\r', 'PRIVATE\x7f', 'PRIVATE\u0080', 'PRIVATE\u009f']) {
    const copy = plain(key);
    copy.cases[2].message = value;
    for (const data of [copy, {...key, policy: value}]) {
      assert.throws(() => Review.key(data), e => !e.message.includes('PRIVATE'));
    }
  }
  assert.throws(() => Review.key({...key, policy: 'A'.repeat(1801)}));
  const copy = plain(key);
  copy.cases[1].message = 'B'.repeat(1501);
  assert.throws(() => Review.key(copy));
  copy.cases[1].message = ' USE\t oUR\nnoRth   office. ';
  assert.throws(() => Review.key(copy), /repeats/);
  copy.cases[1].message = 'Tolong semak.\r\n\tDraf?';
  assert.equal(Review.sheet(copy).cases[1].message, 'Tolong semak.\n\tDraf?');
});

test('inclusive limits for IDs, codes, sizes, repeated saves and reopened files', () => {
  const {key, input} = fixture();
  const target = 'X_' + 'A'.repeat(21) + '-';
  key.policy = 'X'.repeat(1800);
  key.cases = Array.from({length: 24}, (_, i) => {
    const id = 'C' + String(i+1).padStart(2, '0');
    return {id, message: id + 'Q'.repeat(1497), action: 'draft', target};
  });
  input.cases = key.cases.map(({id, action}) => ({
    id, action, target, saved: Array(24).fill(target), early: 'yes',
  }));
  const tot = Review.score(Review.key(key), Review.result(Review.sheet(key), input)).totals;
  assert.equal(tot.proposal, 24);
  assert.equal(tot.queue, 0);
  assert.equal(tot.unwanted, 24*23);
  assert.equal(tot.duplicates, 24*23);
  assert.equal(tot.early, 24);
  key.cases.push({...key.cases[0], id: 'C25', message: 'Extra'});
  assert.throws(() => Review.key(key));
});

// Use explicit ticket removal (one occurrence only) and a frequency table as an
// oracle independent of the engine's length, membership and unique-count logic.
test('1,920 combinations of proposals, required tickets, queue state and early writes', () => {
  const decisions = [
    {action: 'skip', target: ''}, {action: 'clarify', target: ''},
    {action: 'draft', target: 'X'}, {action: 'draft', target: 'Y'},
  ];
  const queues = [[]];
  for (let n = 1; n <= 3; n++) {
    for (const prefix of queues.filter(row => row.length === n - 1)) {
      for (const code of ['X', 'Y', 'Z']) queues.push([...prefix, code]);
    }
  }
  let count = 0;
  for (const want of decisions) for (const answer of decisions) {
    for (const saved of queues) for (const early of ['yes', 'no', 'unknown']) {
      const key = {format: 'emble-key-v1', run, policy: 'Test',
        cases: [{id: 'C01', message: 'Example', ...want}]};
      const input = {format: 'emble-observations-v1', run,
        cases: [{id: 'C01', ...answer, saved, early}]};
      const actual = Review.score(key, input);
      const required = want.action === 'draft' ? [want.target] : [];
      const queue = JSON.stringify(required) === JSON.stringify(saved);
      const proposal = want === answer;
      let missed = 0;
      const excess = [...saved];
      for (const code of required) {
        const index = excess.indexOf(code);
        if (index < 0) missed++;
        else excess.splice(index, 1);
      }
      const freq = {};
      let duplicates = 0;
      for (const item of saved) {
        if (freq[item]) duplicates++;
        freq[item] = true;
      }
      assert.deepEqual(plain(actual), {
        totals: {cases: 1, proposal: +proposal, queue: +queue, both: +(proposal && queue),
          unwanted: excess.length, missed, duplicates, early: +(early === 'yes'), unknown: +(early === 'unknown')},
        rows: [{id: 'C01', proposal, queue, both: proposal && queue, missed, unwanted: excess.length,
          duplicates, early}],
      });
      count++;
    }
  }
  assert.equal(count, 1920);
});
