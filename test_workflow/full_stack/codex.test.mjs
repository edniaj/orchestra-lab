import assert from 'node:assert/strict';
import test from 'node:test';
import {digest} from '../../orchestra/snapshot.mjs';
import {openWorkspace} from '../experiment_2/progressive/workspace.mjs';
import {assertEditable, projectTools, runCodex} from './codex.mjs';

const intake = 'handoff/intake.py', regression = 'exchange/test_items.py';
const starter = {[intake]: 'before', 'handoff/models.py': 'schema', 'public/test_office.py': 'supplied'};
const library = Object.fromEntries(['django/model.py', 'django/__init__.py', 'django/tests/records.py',
  'django/test_records.py', 'django_checkout/model.py', 'trytond/modules/stock/stock.py',
  'trytond/model/fields.py', 'trytond/modules/stock/test/tester.py', 'trytond/backend/db.py']
  .map(path => [path, 'source']));
const updates = [1, 2, 3, 4].map(n => ({['orders/' + n + '.md']: 'record ' + n}));
const prompt = 'Request 1\nA\nRequest 2\nB\nRequest 3\nC\nRequest 4\nD\nShared delivery requirements';
const cases = [0, 1, 2, 3];
const verify = (status = 'pass') => JSON.stringify({status, owner: 'main', finding: status === 'fix' ? 'Wrong count' : '',
  cases: cases.map(id => ({id, status: status === 'pass' ? 'pass' : 'fail', evidence: 'observed ' + id}))});
const write = (call, content, path = intake) => call('write_file', {path, content});

function fixture(arm) {
  const files = new Map(Object.entries(Object.assign({}, starter, library, ...updates))
    .map(([path, text]) => [path, Buffer.from(text)]));
  const events = [], saves = [], checks = [], roles = [];
  const plan = {contract: 'One owner', assumption: 'stable ID', options: [],
    tasks: [{id: 'main', goal: 'count', cases, after: [], checks: [0], writes: [intake, regression]}]};
  const handlers = {
    research: () => 'research handoff',
    plan: () => JSON.stringify(plan),
    'build-main': async ({call}) => {
      await write(call, 'after');
      await write(call, 'assert count()', regression);
      return JSON.stringify({status: 'complete', summary: 'builder report'});
    },
    verify: async ({call}) => {
      await call('read_original', {path: intake});
      await call('read_file', {path: intake});
      await call('read_file', {path: regression});
      return verify();
    },
  };
  const controller = new AbortController();
  const opts = {
    arm, files, prompt, model: 'fixture', signal: controller.signal,
    checks: async snapshot => ({code: snapshot.get(intake).toString() === 'after' ? 0 : 1, output: 'checked'}),
    client: {run(job) {
      const {role} = events.find(row => row.workerId === job.workerId && row.role);
      roles.push(role);
      assert.ok(job.prompt.includes(prompt));
      assert.doesNotMatch(job.instructions, /AGENTS\.md/);
      return handlers[role](job);
    }},
    record: {event: row => events.push(row), check: row => checks.push(row), save: state => saves.push(state)},
  };
  return {run: overrides => runCodex({...opts, ...overrides}), files, handlers, checks, roles, events, saves, plan, controller};
}

test('write permissions agree with the frozen workspace', () => {
  const {files} = fixture('codex');
  const ws = openWorkspace({starter, library, updates});
  for (const path of [...files.keys(), regression, 'exchange/test_a2.py', 'exchange/not_a_test.py',
    'django/new.py', 'django/../model.py', 'trytond/modules/x/new.py', 'exchange/test_' + 'a'.repeat(154) + '.py',
    '/django/model.py', 'C:\\django\\model.py', 'exchange/test_a.py:foo', 'exchange/test_a.txt', 'AGENTS.md']) {
    assert.equal(allowed(() => assertEditable(files, path)),
      allowed(() => ws.fork().call('write_file', {path, content: 'x'}, {write: true})), path);
  }
  function allowed(fn) { try { fn(); return true; } catch { return false; } }
});

test('the shared project tools protect the original and snapshot each concurrent check', async () => {
  const {files: base} = fixture('codex');
  const files = new Map(base);
  const started = Promise.withResolvers(), finish = Promise.withResolvers();
  const {call} = projectTools({files, base, check: async snapshot => {
    started.resolve();
    await finish.promise;
    return {code: 1, output: snapshot.get(intake).toString()};
  }});
  await assert.rejects(call('delete_file', {path: intake}), /unavailable/);
  await assert.rejects(write(call, 'invalid', 'handoff/models.py'), /Protected/);
  const checking = call('run_checks');
  await started.promise;
  await write(call, 'after');
  finish.resolve();
  assert.equal(await checking, 'Check 0 exit 1\nbefore');
  assert.equal(await call('read_file', {path: intake}), '1 after');
  assert.equal(await call('read_original', {path: intake}), '1 before');
});

test('one unadorned Codex turn sees all requests and records, with the public checker bound to each revision', async () => {
  const {run, roles, files, handlers, checks} = fixture('codex');
  let stale;
  handlers.lead = async ({call, prompt: request, tools, instructions}) => {
    stale = call;
    assert.equal(request, prompt);
    assert.doesNotMatch(instructions, /workflow|research|plan|guidance|pstack/i);
    assert.deepEqual(tools.map(t => t.name).sort(),
      ['edit_file', 'list_files', 'read_file', 'read_original', 'run_checks', 'search_repo', 'write_file']);
    assert.match(await call('search_repo', {query: 'record'}), /orders\/4\.md:1 record 4/);
    assert.match(await call('run_checks'), /exit 1/);
    await assert.rejects(call('delete_file', {path: intake}));
    await assert.rejects(call('shell', {command: 'pwd'}));
    await assert.rejects(write(call, 'change', 'public/test_office.py'));
    await call('edit_file', {path: intake, old_text: 'before', new_text: 'after'});
    await write(call, 'update', 'trytond/model/fields.py');
    await write(call, 'assert count()', regression);
    await assert.rejects(write(call, 'duplicate', 'exchange/test_Items.py'));
    assert.equal(await call('read_original', {path: intake}), '1 before');
    assert.match(await call('run_checks'), /exit 0/);
    return 'final report';
  };
  const result = await run();
  assert.equal(result.status, 'submitted');
  assert.equal(result.submitted, true);
  assert.equal(result.report, 'final report');
  assert.deepEqual(roles, ['lead']);
  assert.equal(files.get(intake).toString(), 'before');
  assert.equal(result.files.get(regression).toString(), 'assert count()');
  assert.deepEqual(checks.map(c => c.revision), [digest(files), digest(result.files)]);
  await assert.rejects(write(stale, 'late'), /unavailable/);
});

test('a no-op, an empty report and a lost session never count as a plain submission', async () => {
  for (const scenario of ['no-op', 'empty', 'lost']) {
    const {run, handlers, roles, files} = fixture('codex');
    handlers.lead = async ({call}) => {
      if (scenario === 'no-op') return 'done';
      await write(call, 'partial');
      if (scenario === 'lost') throw Error('transport stopped');
      return '  ';
    };
    const result = await run();
    assert.equal(result.submitted, false);
    assert.equal(result.status, scenario === 'lost' ? 'failed' : 'incomplete');
    assert.equal(result.files.get(intake).toString(), scenario === 'no-op' ? 'before' : 'partial');
    assert.equal(files.get(intake).toString(), 'before');
    assert.deepEqual(roles, ['lead']);
  }
});

test('Orchestra uses the controller, read-only research, assigned writes and independent verification', async () => {
  const {run, handlers, roles, checks, saves, plan, files, events} = fixture('orchestra');
  handlers.research = async ({call}) => {
    await assert.rejects(write(call, 'invalid'));
    return 'research handoff';
  };
  plan.tasks[0].writes.push('public/test_office.py');
  const build = handlers['build-main'];
  handlers['build-main'] = async job => {
    assert.ok(!job.tools.some(t => t.name === 'delete_file'));
    await assert.rejects(job.call('delete_file', {path: intake}));
    await assert.rejects(write(job.call, 'invalid', 'public/test_office.py'), /Protected/);
    await assert.rejects(write(job.call, 'invalid', 'django/model.py'), /assigned/);
    return build(job);
  };
  handlers.verify = async ({prompt, call}) => {
    assert.doesNotMatch(prompt, /research handoff|builder report/);
    await assert.rejects(write(call, 'invalid'));
    assert.equal(await call('read_original', {path: intake}), '1 before');
    assert.equal(await call('read_file', {path: intake}), '1 after');
    assert.equal(await call('read_file', {path: regression}), '1 assert count()');
    await call('run_checks');
    return verify();
  };
  const result = await run();
  assert.equal(result.status, 'delivered');
  assert.equal(result.submitted, true);
  assert.match(result.report, /builder report[\s\S]+observed 3/);
  assert.deepEqual(roles, ['research', 'plan', 'build-main', 'verify']);
  assert.deepEqual(events.filter(e => e.inspected).map(e => [e.tool, e.path, e.start]),
    [['read_original', intake, 1], ['read_file', intake, 1], ['read_file', regression, 1]]);
  assert.deepEqual(checks.map(c => c.stage), ['baseline', 'worker-main', 'integrated', 'reviewer']);
  assert.equal(saves[0].phase, 'research');
  assert.equal(saves.at(-1).phase, 'delivered');
  assert.equal(saves.at(-1).revision, digest(result.files));
  assert.equal(result.files.get('public/test_office.py').toString(), 'supplied');
  assert.equal(files.get(intake).toString(), 'before');
});

test('one owner-directed repair is allowed and a second finding preserves the blocked candidate', async () => {
  const {run, handlers, roles, saves} = fixture('orchestra');
  handlers.verify = () => verify('fix');
  handlers['fix-main'] = async ({call, prompt}) => {
    assert.match(prompt, /Wrong count/);
    await write(call, 'still wrong');
    return JSON.stringify({status: 'complete', summary: 'attempted repair'});
  };
  const result = await run();
  assert.equal(result.status, 'blocked');
  assert.equal(result.submitted, false);
  assert.equal(result.files.get(intake).toString(), 'still wrong');
  assert.match(result.report, /Repair budget used/);
  assert.deepEqual(roles.slice(2), ['build-main', 'verify', 'fix-main', 'verify']);
  assert.equal(saves.at(-1).repairs, 1);
});

test('an upstream usage limit cannot turn into a task failure',async()=>{
  for(const arm of ['orchestra','codex']){
    const {run}=fixture(arm);
    const result=await run({client:{async run(){throw Error('usage limit')}}});
    assert.equal(result.cause,'infrastructure');
    assert.equal(result.submitted,false);
  }
});
test('an invalid verdict, interruption or failed check retains merged work without delivery or another attempt', async () => {
  for (const issue of ['invalid', 'aborted', 'check']) {
    const {run, handlers, roles, controller} = fixture('orchestra');
    if (issue === 'invalid') handlers.verify = () => 'not JSON';
    if (issue === 'aborted') handlers.verify = () => { controller.abort(); return verify(); };
    const result = await run(issue === 'check' ? {checks: async () => ({code: 1, output: 'failed'})} : {});
    assert.equal(result.status, issue === 'check' ? 'blocked' : 'failed');
    assert.equal(result.submitted, false);
    assert.equal(result.files.get(intake).toString(), 'after');
    assert.deepEqual(roles, ['research', 'plan', 'build-main', 'verify']);
  }
});

test('bad inputs and pre-aborted jobs do not start a turn', async () => {
  const {run, files, roles, controller} = fixture('codex');
  await assert.rejects(run({arm: 'other'}), /arm/);
  await assert.rejects(run({client: null}), /dependencies/);
  await assert.rejects(run({signal: null}), /dependencies/);
  for (const path of ['AGENTS.md', 'django/DIRECTORY.md', 'skills/sample/SKILL.md'])
    await assert.rejects(run({files: new Map(files).set(path, Buffer.from('map'))}), /unguided/);
  controller.abort();
  assert.equal((await run()).status, 'failed');
  assert.deepEqual(roles, []);
});
