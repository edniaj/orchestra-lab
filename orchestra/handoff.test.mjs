import assert from 'node:assert/strict';
import test from 'node:test';
import {execute} from './run.mjs';
import {digest} from './snapshot.mjs';

// Both surfaces can show the right number for different brokers. Only the
// combined check compares identities. No model sessions or shell commands.
const task = (id, index, after = []) => ({
  id, after, writes: [id], goal: 'Use the published forecast', cases: [index], checks: [index],
});
const approved = () => ({
  status: 'pass',
  cases: ['screen', 'csv'].map((name, id) => ({id, status: 'pass', evidence: name + ' shows A:90'})),
});

function forecast({tasks = [task('screen', 0), task('csv', 1)], csv = 'A:90', review = approved(), blocked} = {}) {
  const brief = {
    request: 'Show the same Wednesday forecast on screen and in the export.',
    confirmed: true, repo: 'fixture', model: 'fake', effort: 'medium', retries: 1,
    cases: ['Screen shows A:90.', 'CSV shows A:90.'],
    checks: [['amount', 'screen'], ['amount', 'csv'], ['same-broker']],
  };
  const plan = {contract: 'Match broker and amount', assumption: 'Broker IDs are stable', options: [], tasks};
  const base = new Map(tasks.map(({id}) => [id, Buffer.from('A:100')]));
  const names = new Map(), roles = [], checks = [], delivered = [];
  const record = {
    event({workerId, role}) { if (role) names.set(workerId, role); },
    check(row) { checks.push(row); },
    save() {},
    deliver(patch) { delivered.push(patch.toString()); },
  };
  const client = {
    async run({workerId, call}) {
      const role = names.get(workerId);
      roles.push(role);
      if (role === 'research') return 'Each surface includes a broker ID.';
      if (role === 'plan') return JSON.stringify(plan);
      if (role === 'verify') {
        for (const path of base.keys()) {
          await call('read_original', {path});
          await call('read_file', {path});
        }
        return JSON.stringify(review);
      }
      assert.match(role, /^build-/);
      const path = role.slice('build-'.length);
      await call('write_file', {path, content: path === 'csv' ? csv : 'A:90'});
      return JSON.stringify(path === blocked
        ? {status: 'blocked', summary: 'Missing broker mapping'}
        : {status: 'complete', summary: 'Updated forecast'});
    },
  };
  const run = () => execute({
    state: {brief}, signal: new AbortController().signal, client, record,
    read: () => new Map(base), patch: (_, files) => Buffer.from(digest(files)),
    check({files, argv: [command, path]}) {
      const field = (name, i) => files.get(name).toString().split(':')[i];
      const ok = command === 'amount' ? field(path, 1) === '90' : field('screen', 0) === field('csv', 0);
      return {code: ok ? 0 : 1, output: ok ? 'ok' : command + ' failed'};
    },
  });
  return {run, roles, checks, delivered};
}

// pstack's visible checks can look clean despite a failing rollup. Here both
// private checks pass but the integrated comparison catches a different broker.
// https://github.com/cursor/plugins/blob/200f83121db39557df1aaed3bd11738d6b4f2eff/pstack/skills/poteto-mode/scripts/watch-pr/policy.test.ts#L72-L91
test('two green workers and an approval cannot hide a broker mismatch', async () => {
  for (const csv of ['B:90', 'A:90']) {
    const {run, checks, delivered} = forecast({csv});
    const state = await run();
    const local = checks.filter(row => row.stage.startsWith('worker-'));
    assert.deepEqual(local.map(row => [row.id, row.code]).sort(), [[0, 0], [1, 0]]);
    const mismatch = csv === 'B:90';
    assert.deepEqual(state.results.map(row => row.code), [0, 0, mismatch ? 1 : 0]);
    assert.equal(state.phase, mismatch ? 'blocked' : 'delivered');
    assert.deepEqual(delivered, mismatch ? [] : [state.revision]);
  }
});

test('a duplicated case cannot stand in for a missing case in a full-length approval', async () => {
  const review = approved();
  review.cases[1] = review.cases[0];
  const {run, delivered} = forecast({review});
  await assert.rejects(run(), /verification/);
  assert.deepEqual(delivered, []);
});

test('a disputed second case defeats approval and an unknown repair owner cannot receive it', async () => {
  for (const status of ['pass', 'fix']) {
    const review = approved();
    review.cases[1] = {id: 1, status: 'fail', evidence: 'Friday’s revision overwrites Wednesday’s CSV value'};
    review.status = status;
    if (status === 'fix') Object.assign(review, {owner: 'export', finding: review.cases[1].evidence});
    const {run, roles, delivered} = forecast({review});
    const state = await run();
    assert.deepEqual(state.results.map(row => row.code), [0, 0, 0]);
    assert.equal(state.phase, 'blocked');
    assert.equal(state.repairs, 0);
    assert.equal(roles.at(-1), 'verify');
    assert.deepEqual(delivered, []);
  }
});

// Noodle parks work despite session completion and skips the pending target.
// Orchestra stops the entire group and keeps only earlier completed groups.
// https://github.com/poteto/noodle/blob/82d2921c52370f23f29086de81ccfb600939c037/loop/loop_merge_reconcile_test.go#L148-L161
// https://github.com/poteto/noodle/blob/82d2921c52370f23f29086de81ccfb600939c037/loop/pending_review_test.go#L178-L214
test('a blocked middle group keeps its predecessor and withholds even the green sibling’s dependent', async () => {
  const tasks = [
    task('report', 0, ['screen']), task('screen', 0, ['rule']), task('csv', 1, ['rule']),
    {...task('rule', 0), checks: [2]},
  ];
  const {run, roles, checks, delivered} = forecast({tasks, blocked: 'csv'});
  const state = await run();
  assert.equal(state.phase, 'blocked');
  assert.match(state.reason, /csv: Missing broker mapping/);
  assert.deepEqual(roles.slice(0, 3), ['research', 'plan', 'build-rule']);
  assert.deepEqual(roles.slice(3).sort(), ['build-csv', 'build-screen']);
  assert.ok(checks.some(row => row.stage === 'worker-screen' && row.code === 0));
  assert.deepEqual(state.work.map(row => row.id), ['rule']);
  assert.deepEqual(state.changes.map(([path]) => path), ['rule']);
  assert.equal(state.wave, 1);
  assert.deepEqual(delivered, []);
});
