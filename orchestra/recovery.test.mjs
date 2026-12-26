import assert from 'node:assert/strict';
import {existsSync, mkdtempDisposableSync, readFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import test from 'node:test';
import {createRun, readState, recording} from './records.mjs';
import {execute} from './run.mjs';
import {digest} from './snapshot.mjs';

// Adapt Noodle's comparisons of recovered state, duplicate dispatches and runtime dumps.
// https://github.com/poteto/noodle/blob/82d2921c52370f23f29086de81ccfb600939c037/internal/integration/resilience_test.go#L60-L95
// https://github.com/poteto/noodle/blob/82d2921c52370f23f29086de81ccfb600939c037/loop/fixture_test.go#L205-L257
// Interrupt at a saved boundary and release the writer as the CLI does on unwinding.
// A hard kill with a stale lock, or an external effect before its save, is outside this test.

const paths = ['rule', 'feed', 'screen', 'csv'];
const snapshot = value => new Map(paths.map(path => [path, Buffer.from(value)]));
const plan = {
  contract: 'Use the forecast available Wednesday on both screen and export.',
  assumption: 'Each revision has a publication date.',
  options: [],
  tasks: paths.map((id, i) => ({
    id, goal: 'Use publication date in ' + id, writes: [id],
    after: i < 2 ? [] : ['rule', 'feed'], cases: [0], checks: [i],
  })),
};

// The first export is wrong. Decide whether to repair from the actual candidate,
// so a restarted reviewer has no need for an in-memory attempt counter.
async function respond(role, {call, prompt}) {
  if (role === 'research') return 'The feed retains Monday’s 90.';
  if (role === 'plan') {
    assert.match(prompt, /feed retains Monday’s 90/);
    return JSON.stringify(plan);
  }
  if (role === 'verify') {
    const values = {};
    for (const path of paths) {
      assert.equal(await call('read_original', {path}), '1 100');
      values[path] = await call('read_file', {path});
    }
    for (const path of ['rule', 'feed', 'screen']) assert.equal(values[path], '1 90');
    const wrong = values.csv === '1 91';
    if (!wrong) assert.equal(values.csv, '1 90');
    return JSON.stringify({
      status: wrong ? 'fix' : 'pass', cases: [{id: 0, status: wrong ? 'fail' : 'pass',
        evidence: JSON.stringify(values)}],
      ...(wrong && {owner: 'csv', finding: 'CSV shows 91 instead of 90.'}),
    });
  }
  const task = plan.tasks.find(t => role === 'build-' + t.id || role === 'fix-' + t.id);
  assert.ok(task, 'Unexpected assignment ' + role);
  for (const path of task.after) assert.equal(await call('read_file', {path}), '1 90');
  if (role === 'fix-csv') {
    assert.match(prompt, /CSV shows 91 instead of 90/);
    assert.equal(await call('read_file', {path: 'csv'}), '1 91');
  }
  await call('write_file', {path: task.id, content: role === 'build-csv' ? '91' : '90'});
  return JSON.stringify({status: 'complete', summary: 'Updated ' + task.id});
}

function boundary({phase, wave = 0, repairs = 0}) {
  return [phase, wave, repairs].join('/');
}

async function session(dir, interruptAfter) {
  const roles = new Map();
  const record = recording(dir, () => {
    if (interruptAfter && boundary(readState(dir)) === interruptAfter) throw Error('Simulated interruption');
  });
  const log = record.event;
  record.event = event => {
    if (event.role) roles.set(event.workerId, event.role);
    log(event);
  };
  try {
    await execute({
      state: readState(dir), record, signal: new AbortController().signal,
      client: {run: job => respond(roles.get(job.workerId), job)},
      read: () => snapshot('100'),
      check: ({files, argv}) => {
        const output = files.get(argv[1]).toString();
        return {code: output === '90' ? 0 : 1, output};
      },
    });
  } finally {
    record.close();
  }
}

// Session IDs and times change. Retain every dispatch and check, including duplicates.
function outcome(dir) {
  const rows = name => readFileSync(join(dir, name + '.jsonl'), 'utf8').trim().split('\n').map(JSON.parse);
  const dispatches = rows('events').filter(row => row.role).map(({role, revision}) => [role, revision]);
  const checks = rows('checks').map(({session, time, ...row}) => row);
  return {state: readState(dir), patch: readFileSync(join(dir, 'changes.patch')), dispatches, checks};
}

test('recovery from each durable stage preserves both parallel waves, the repair and delivery', async t => {
  using root = mkdtempDisposableSync(join(tmpdir(), 'orchestra-recovery-'));
  const start = () => createRun({
    repo: join(root.path, 'fixture'), request: 'Show the Wednesday forecast.',
    corrections: ['Include exports.'], confirmed: true, model: 'fake', effort: 'medium', retries: 1,
    cases: ['Screen and CSV both show 90.'], checks: paths.map(path => ['compare', path]),
  }, join(root.path, 'runs'));
  const control = start();
  await session(control);
  const expected = outcome(control);
  assert.equal(expected.state.phase, 'delivered');
  assert.equal(expected.state.revision, digest(snapshot('90')));
  assert.deepEqual(expected.state.history.map(x => x.outcome), ['fix', 'pass']);
  assert.deepEqual(expected.dispatches.map(([role]) => role), [
    'research', 'plan', 'build-rule', 'build-feed', 'build-screen', 'build-csv', 'verify', 'fix-csv', 'verify',
  ]);
  assert.equal(expected.checks.length, 4 + 4 + 2 + 4 + 1 + 4); // Includes two combined checks before the consumers.
  const early = expected.checks.filter(c=>c.stage==='integration');
  const combined = snapshot('100');
  for (const path of ['rule','feed']) combined.set(path, Buffer.from('90'));
  assert.deepEqual(early.map(c=>[c.id,c.revision,c.code]), [0,1].map(i=>[i,digest(combined),0]));
  assert.equal(expected.state.wave, 2);
  assert.equal(expected.state.repairs, 1);

  // The persisted phase names the next action. A second save for a failure in
  // an unfinished group can share the same phase, so interrupt on the first match.
  for (const [completed, cut, dispatched] of [
    ['initial snapshot', 'research/0/0', 0],
    ['research', 'plan/0/0', 1],
    ['plan', 'baseline/0/0', 2],
    ['baseline', 'build/0/0', 2],
    ['merged prerequisites', 'integrate/1/0', 4],
    ['rule and feed', 'build/1/0', 4],
    ['screen and CSV', 'verify/2/0', 6],
    ['repair assignment', 'fix/2/0', 7],
    ['reserved repair', 'fix/2/1', 7],
    ['repair', 'verify/2/1', 8],
    ['delivery', 'delivered/2/1', 9],
  ]) {
    await t.test('after ' + completed, async () => {
      const dir = start();
      await assert.rejects(session(dir, cut), /Simulated interruption/);
      assert.equal(boundary(readState(dir)), cut);
      const events = readFileSync(join(dir, 'events.jsonl'), 'utf8').trim().split('\n').map(JSON.parse);
      assert.equal(events.filter(row => row.completed).length, dispatched);
      if (completed === 'delivery') {
        await assert.rejects(session(dir), /finished/);
      } else {
        assert.equal(existsSync(join(dir, 'changes.patch')), false);
        await session(dir);
      }
      assert.deepEqual(outcome(dir), expected);
    });
  }
});
