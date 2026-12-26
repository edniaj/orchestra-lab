import assert from 'node:assert/strict';
import test from 'node:test';
import {execute} from './run.mjs';
import {digest} from './snapshot.mjs';

const task = (id, path, after = []) => ({
  id, after, goal: 'Format the title list', writes: [path], cases: [0], checks: [0],
});
const issues = [
  {path: 'reader.json', finding: 'Surrounding spaces survive on Blue'},
  {path: 'separator.txt', finding: 'Separator between titles should be a pipe'},
  {path: 'reader.json', finding: 'Empty line creates a third title'},
];
const handoff = {status: 'handoff', summary: 'Private integration notes', issues};
const complete = {status: 'complete', summary: 'Private implementation notes'};
async function write(call, path, content, report = complete) {
  await call('write_file', {path, content});
  return JSON.stringify(report);
}

// The caller activates two independently built components. Only the combined
// output can demonstrate that both components work before the next wave.
function fixture(report = handoff) {
  const brief = {
    request: 'Trim the titles, omit blank lines and join with a pipe.',
    confirmed: true, repo: 'fixture', model: 'fake', effort: 'medium', retries: 2,
    cases: ['The list with padded Blue, a blank line and Gold yields Blue|Gold.'],
    checks: [['format-titles']],
  };
  const plan = {
    contract: 'The caller reads titles and joins them.', assumption: 'One title per line.', options: [],
    tasks: [task('parse', 'reader.json'), task('format', 'separator.txt'),
      task('supervisor', 'caller.txt', ['parse', 'format']), task('example', 'sample.txt', ['supervisor'])],
  };
  const base = new Map([
    ['reader.json', '{}'], ['separator.txt', ';'], ['caller.txt', 'raw'], ['sample.txt', 'old'],
  ].map(([path, text]) => [path, Buffer.from(text)]));
  const names = new Map(), roles = [], delivered = [];
  const record = {
    event({workerId, role}) { if (role) names.set(workerId, role); },
    check() {}, save() {},
    deliver(patch) { delivered.push(patch.toString()); },
  };
  const handlers = {
    research: () => 'Caller currently returns raw lines.',
    plan: () => JSON.stringify(plan),
    'build-parse': ({call}) => write(call, 'reader.json', '{"trim":false,"skipBlank":false}'),
    'build-format': ({call}) => write(call, 'separator.txt', ','),
    'build-supervisor': async ({call}) => {
      await assert.rejects(call('write_file', {path: 'reader.json', content: '{}'}), /assigned/);
      const response = await write(call, 'caller.txt', 'format', report);
      assert.match(await call('run_checks'), /exit 1/);
      return response;
    },
    'fix-parse': async ({call, prompt}) => {
      assert.ok(prompt.includes(issues[0].finding) && prompt.includes(issues[2].finding));
      assert.ok(!prompt.includes(issues[1].finding));
      assert.equal(await call('read_file', {path: 'caller.txt'}), '1 format');
      await assert.rejects(call('write_file', {path: 'separator.txt', content: '|'}), /assigned/);
      return write(call, 'reader.json', '{"trim":true,"skipBlank":true}');
    },
    'fix-format': async ({call, prompt}) => {
      assert.ok(prompt.includes(issues[1].finding));
      assert.ok(!prompt.includes(issues[0].finding) && !prompt.includes(issues[2].finding));
      assert.equal(await call('read_file', {path: 'caller.txt'}), '1 format');
      assert.equal(await call('read_file', {path: 'separator.txt'}), '1 ,');
      await assert.rejects(call('delete_file', {path: 'caller.txt'}), /assigned/);
      return write(call, 'separator.txt', '|');
    },
    'build-example': async ({call}) => {
      assert.match(await call('run_checks'), /exit 0\nBlue\|Gold/);
      return write(call, 'sample.txt', 'Blue|Gold');
    },
    verify: async ({call, prompt, instructions}) => {
      const input = prompt + instructions;
      for (const text of [complete.summary, handoff.summary, ...issues.map(i => i.finding)])
        assert.ok(!input.includes(text), 'Verifier received builder text');
      for (const path of base.keys()) {
        await call('read_original', {path});
        await call('read_file', {path});
      }
      assert.match(await call('run_checks'), /exit 0\nBlue\|Gold/);
      return JSON.stringify({status: 'pass', cases: [{id: 0, status: 'pass', evidence: 'Blue|Gold'}]});
    },
  };
  const client = {
    run(job) {
      const role = names.get(job.workerId);
      roles.push(role);
      assert.ok(handlers[role], 'Unexpected assignment ' + role);
      return handlers[role](job);
    },
  };
  const run = (state = {brief}) => execute({
    state, client, record, signal: new AbortController().signal,
    read: () => new Map(base), patch: (_, files) => Buffer.from(digest(files)),
    check({files}) {
      const {trim, skipBlank} = JSON.parse(files.get('reader.json').toString());
      let output = ' Blue \n\nGold';
      if (files.get('caller.txt').toString() === 'format') {
        output = output.split('\n').map(s => trim ? s.trim() : s)
          .filter(s => !skipBlank || s).join(files.get('separator.txt').toString());
      }
      return {code: output === 'Blue|Gold' ? 0 : 1, output};
    },
  });
  return {run, brief, plan, handlers, roles, delivered, record};
}

test('a supervisor transfers three findings to two owners before dependents and fresh review', async () => {
  const {run, roles, delivered} = fixture();
  const state = await run();
  assert.equal(state.phase, 'delivered');
  assert.equal(state.repairs, 2);
  assert.deepEqual(roles.filter(r => r.startsWith('fix-')).sort(), ['fix-format', 'fix-parse']);
  assert.deepEqual(roles.slice(-2), ['build-example', 'verify']);
  assert.deepEqual(state.results.map(r => [r.revision, r.code]), [[state.revision, 0]]);
  assert.deepEqual(delivered, [state.revision]);
});

test('resuming between two owners preserves the first repair and runs only the remaining work', async () => {
  const {run, record, roles, delivered} = fixture();
  let checkpoint;
  record.save = state => {
    if (state.repairs === 1 && state.work.at(-1).id === 'parse') {
      checkpoint = JSON.stringify(state);
      throw Error('Stopped after saving the first repair');
    }
  };
  await assert.rejects(run(), /Stopped after saving the first repair/);
  assert.equal(roles.at(-1), 'fix-parse');
  assert.deepEqual(delivered, []);
  const completed = roles.length;
  const state = await run(JSON.parse(checkpoint));
  assert.deepEqual(roles.slice(completed), ['fix-format', 'build-example', 'verify']);
  assert.equal(state.repairs, 2);
  assert.equal(state.phase, 'delivered');
  assert.deepEqual(delivered, [state.revision]);
});

test('a same-wave owner receives the merged candidate before fresh verification', async () => {
  const {run, plan, roles, delivered} = fixture();
  plan.tasks.find(t => t.id === 'supervisor').after = ['parse'];
  plan.tasks.find(t => t.id === 'format').after = ['parse'];
  plan.tasks.pop();
  const state = await run();
  assert.equal(state.phase, 'delivered');
  assert.deepEqual(roles.slice(-3, -1).sort(), ['fix-format', 'fix-parse']);
  assert.equal(roles.at(-1), 'verify');
  assert.deepEqual(delivered, [state.revision]);
});

test('insufficient retries stop a two-owner handoff before either repair starts', async () => {
  for (const retries of [0, 1]) {
    const {run, brief, roles, delivered} = fixture();
    brief.retries = retries;
    const state = await run();
    assert.equal(state.phase, 'blocked');
    assert.equal(state.repairs, 0);
    assert.equal(roles.at(-1), 'build-supervisor');
    assert.deepEqual(delivered, []);
  }
});

test('a repair can transfer a remaining defect only within the same budget', async () => {
  for (const retries of [1, 2]) {
    const {run, brief, roles, handlers, delivered} = fixture({...handoff, issues: [issues[0], issues[2]]});
    brief.retries = retries;
    const parse = handlers['fix-parse'];
    handlers['fix-parse'] = async job => {
      await parse(job);
      assert.match(await job.call('run_checks'), /exit 1\nBlue,Gold/);
      return JSON.stringify({...handoff, issues: [issues[1]]});
    };
    const state = await run();
    assert.equal(state.repairs, retries);
    assert.deepEqual(roles.slice(roles.indexOf('fix-parse')), retries === 1
      ? ['fix-parse'] : ['fix-parse', 'fix-format', 'build-example', 'verify']);
    assert.equal(state.phase, retries === 1 ? 'blocked' : 'delivered');
    assert.deepEqual(delivered, retries === 1 ? [] : [state.revision]);
  }
});

test('a misdirected owner can redirect without editing, but both repairs count and checks still bind', async () => {
  for (const broken of [false, true]) {
    const {run, plan, handlers, roles, delivered} = fixture({...handoff,
      issues: [{path: 'reader.json', finding: 'Blue,Gold appears as one title instead of two'}]});
    plan.tasks.pop();
    handlers['build-parse'] = ({call}) => write(call, 'reader.json', '{"trim":true,"skipBlank":true}');
    handlers['fix-parse'] = async ({call}) => {
      assert.match(await call('run_checks'), /exit 1\nBlue,Gold/);
      return JSON.stringify({...handoff, issues: [issues[1]]});
    };
    if (broken) {
      handlers['fix-format'] = ({call}) => write(call, 'separator.txt', ';');
      handlers.verify = async ({call}) => {
        for (const {writes: [path]} of plan.tasks) {
          await call('read_original', {path});
          await call('read_file', {path});
        }
        return JSON.stringify({status: 'pass', cases: [{id: 0, status: 'pass', evidence: 'Two titles'}]});
      };
    }
    const state = await run();
    assert.deepEqual(roles.slice(-3), ['fix-parse', 'fix-format', 'verify']);
    assert.equal(state.repairs, 2);
    assert.equal(state.results[0].code, broken ? 1 : 0);
    assert.equal(state.phase, broken ? 'blocked' : 'delivered');
    assert.deepEqual(delivered, broken ? [] : [state.revision]);
  }
});

test('an owner who reports completion without a change cannot clear a handoff', async () => {
  const {run, handlers, roles, delivered} = fixture({...handoff, issues: [issues[1]]});
  handlers['fix-format'] = () => JSON.stringify(complete);
  const state = await run();
  assert.equal(state.phase, 'blocked');
  assert.equal(state.repairs, 1);
  assert.equal(roles.at(-1), 'fix-format');
  assert.deepEqual(delivered, []);
});

test('the verifier cannot spend a third repair after two owner transfers', async () => {
  const {run, handlers, roles, delivered} = fixture();
  handlers.verify = () => JSON.stringify({status: 'fix', owner: 'supervisor', finding: 'Mixed newlines',
    cases: [{id: 0, status: 'fail', evidence: 'A carriage return was retained'}]});
  const state = await run();
  assert.equal(state.phase, 'blocked');
  assert.equal(state.repairs, 2);
  assert.equal(roles.at(-1), 'verify');
  assert.deepEqual(delivered, []);
});

test('unknown, inexact, self, future and malformed requests cannot transfer even a valid sibling issue', async () => {
  for (const invalid of [
    ...['other.txt', 'Reader.json', './reader.json', 'caller.txt', 'sample.txt'].map(path => ({...issues[0], path})),
    null, {path: 'reader.json'}, {...issues[0], finding: ' '}, {...issues[0], owner: 'format'},
  ]) {
    const {run, roles, delivered} = fixture({...handoff, issues: [issues[1], invalid]});
    const state = await run();
    assert.equal(state.phase, 'blocked', JSON.stringify(invalid));
    assert.equal(state.repairs, 0);
    assert.equal(roles.at(-1), 'build-supervisor');
    assert.deepEqual(state.changes.map(([path]) => path), ['reader.json', 'separator.txt']);
    assert.deepEqual(delivered, []);
  }
});

test('a hard blocker in the same wave takes precedence over an actionable transfer', async () => {
  const {run, plan, handlers, roles, delivered} = fixture();
  plan.tasks.find(t => t.id === 'example').after = ['parse', 'format'];
  handlers['build-example'] = ({call}) => write(call, 'sample.txt', 'private draft',
    {status: 'blocked', summary: 'Missing owner decision on sample data'});
  const state = await run();
  assert.equal(state.phase, 'blocked');
  assert.match(state.reason, /Missing owner decision/);
  assert.deepEqual(roles.slice(-2).sort(), ['build-example', 'build-supervisor']);
  assert.equal(state.repairs, 0);
  assert.deepEqual(state.changes.map(([path]) => path), ['reader.json', 'separator.txt']);
  assert.deepEqual(delivered, []);
});
