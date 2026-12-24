// node --test test_workflow/verify-runner.test.mjs
// Offline. Only Git and temporary synthetic repositories are used.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {cpSync, mkdirSync, mkdtempDisposableSync, readFileSync, realpathSync, writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {dirname, join} from 'node:path';
import {after, test} from 'node:test';
import {deliver} from './runner/team.mjs';
import {createTelemetry} from './runner/telemetry.mjs';
import {openWorkspace} from './runner/workspace.mjs';

const temp = mkdtempDisposableSync(join(tmpdir(), 'mission-runner-test-'));
after(() => {
  assert.equal(dirname(realpathSync(temp.path)), realpathSync(tmpdir()));
  temp.remove();
});
const source = 'pilotapp/widget.py';
const original = '# one\n# two\n# three\n# four\n';
const map = 'Synthetic root map. See guides/topic.md.';
const ticket = 'Repair the widget.';
const delivery = 'Design, implement and test the change.';
const read = (dir, path) => readFileSync(join(dir, path), 'utf8');
const events = dir => read(dir, 'events.jsonl').trim().split('\n').map(line => JSON.parse(line));

function fixture(setup) {
  const checkout = join(temp.path, setup);
  mkdirSync(join(checkout, 'pilotapp'), {recursive: true});
  writeFileSync(join(checkout, 'SCENARIO.md'), 'Widget requirements.\n');
  for (const name of ['__init__', 'settings', 'tests', 'models', 'urls', 'feed']) {
    writeFileSync(join(checkout, 'pilotapp', name + '.py'), '');
  }
  writeFileSync(join(checkout, source), original);
  if (setup === 'guided') {
    writeFileSync(join(checkout, 'AGENTS.md'), map);
    mkdirSync(join(checkout, 'guides'));
    writeFileSync(join(checkout, 'guides/topic.md'), 'Detail loaded on demand.');
  }
  const git = (...args) => execFileSync('git', ['-C', checkout, '-c', 'core.autocrlf=false', ...args],
    {encoding: 'utf8', windowsHide: true}).trim();
  git('init', '--quiet', '--template=');
  git('add', '-f', '--', '.');
  git('-c', 'user.name=Fixture', '-c', 'user.email=fixture@example.invalid',
    'commit', '--quiet', '--no-gpg-sign', '-m', 'Synthetic widget');
  return {checkout, revision: git('rev-parse', 'HEAD')};
}
const fixtures = {original: fixture('original'), guided: fixture('guided')};

let sequence = 0;
function attempt({mission = 'M2', method = 'codex', setup = 'original', trigger = null,
  limits = {input: 10000, output: 1000}, onLimit = assert.fail} = {}) {
  const runId = 'offline-' + ++sequence;
  const dir = join(temp.path, runId);
  mkdirSync(dir);
  const row = {attempt_id: runId, mission, method, repo_setup: setup,
    compaction: trigger === null ? 'default_compaction' : 'early_compaction'};
  const {checkout, revision} = fixtures[setup];
  const workspace = openWorkspace({checkout, mission});
  const telemetry = createTelemetry({dir, runId, row, model: 'stub', trigger, limits, onLimit});
  const research = method === 'codex' ? '' : 'Instructions for the first researcher.';
  const deliverWith = (run, runChecks = assert.fail) => deliver({
    row, ticket, delivery, research, revision, dir, workspace, telemetry,
    signal: new AbortController().signal, transport: {run}, runChecks,
  });
  return {deliverWith, row, workspace, telemetry, dir, research};
}
const usage = (input_tokens, output_tokens = 2, window_tokens = 64000) =>
  ({input_tokens, output_tokens, window_tokens, cached_input_tokens: 1});
const builder = {role: 'builder', assignment: 'Implement the change.'};
const scout = {role: 'researcher', assignment: 'Check the existing behavior.'};
const design = {kind: 'design', content: 'Preserve the widget interface.'};

test('Codex gets the same ticket, delivery requirements and tools in either setup', async () => {
  const packets = [];
  for (const setup of ['original', 'guided']) {
    const {deliverWith, telemetry, dir} = attempt({setup});
    const result = await deliverWith(async ({workerId, instructions, prompt}) => {
      assert.equal(workerId, 'lead');
      assert.equal(prompt, ticket + '\n\n' + delivery);
      assert.equal(instructions.includes(map), setup === 'guided');
      assert.ok(!instructions.includes('Detail loaded on demand.'));
      telemetry.usage(workerId, usage(100));
      return 'No patch.';
    });
    assert.equal(result.submitted, false);
    const line = telemetry.finish({status: 'no_submission'});
    assert.equal(line.root_map_loaded, setup === 'guided');
    assert.equal(line.handoffs, 0);
    assert.equal(line.guides_opened, 0);
    assert.equal(line.helpers_launched, 0);
    assert.equal(line.helper_input_tokens, 0);
    assert.equal(line.helper_peak_input_tokens, '');
    assert.equal(line.submission_ms, '');
    assert.equal(line.first_patch_ms, '');
    packets.push(JSON.parse(read(dir, 'lead-input.json')));
  }
  assert.deepEqual(packets[0].tools, packets[1].tools);
  assert.ok(packets[0].tools.some(t => t.name === 'assign_helpers'));
});

test('a mismatched root map stops the attempt before any worker starts', async () => {
  for (const setup of ['original', 'guided']) {
    const {row, deliverWith, dir, telemetry} = attempt({setup});
    row.repo_setup = setup === 'guided' ? 'original' : 'guided';
    await assert.rejects(deliverWith(assert.fail), /Unexpected guidance setup/);
    telemetry.finish({never_started: true});
    assert.deepEqual(events(dir).map(e => e.type), ['run_start', 'run_end']);
  }
});

for (const [mission, method, setup] of [
  ['M4', 'codex', 'original'], ['M2', 'dex', 'guided'], ['M4', 'dex', 'guided'],
]) {
  test(`${mission} ${method} has one handoff and the successor sees only explicitly saved work`, async () => {
    const {deliverWith, dir, telemetry, research} = attempt({mission, method, setup, trigger: 18500});
    const workers = [];
    const result = await deliverWith(async ({workerId, tools, prompt, instructions, call}) => {
      workers.push(workerId);
      const writable = tools.some(t => t.name === 'write_file');
      assert.equal(instructions.includes(map), setup === 'guided');
      assert.ok(prompt.includes(ticket));
      if (workerId === 'helper-1') {
        assert.equal(writable, false);
        telemetry.usage(workerId, usage(55, 5));
        telemetry.compaction(workerId);
        return 'Unsaved scout report.';
      }
      assert.ok(prompt.includes(delivery));
      if (workerId === 'lead-research') {
        assert.equal(writable, false);
        if (research) assert.ok(prompt.includes(research));
        assert.match(await call('assign_helpers', {jobs: [builder]}), /Only researchers/);
        assert.match(await call('save_note', design), /research or progress/);
        assert.match(await call('assign_helpers', {jobs: [scout]}), /Unsaved scout/);
        await call('save_note', {kind: 'research', content: 'Obsolete finding.'});
        await call('save_note', {kind: 'research', content: 'Latest finding.'});
        telemetry.usage(workerId, usage(180, 10, 32000));
        telemetry.compaction(workerId);
        telemetry.usage(workerId, usage(70, 4));
        return 'Unsaved research report.';
      }
      assert.equal(workerId, 'lead');
      assert.equal(writable, true);
      assert.doesNotMatch(prompt + instructions, /Unsaved|Obsolete|Instructions for the first researcher/);
      assert.equal(await call('read_notes'), 'RESEARCH\nLatest finding.');
      assert.match(await call('write_file', {path: source, content: '# changed'}), /Save a design/);
      await call('save_note', design);
      await call('write_file', {path: source, content: '# changed'});
      telemetry.usage(workerId, usage(160, 8));
      return 'Ready.';
    });
    assert.deepEqual(workers, ['lead-research', 'helper-1', 'lead']);
    assert.ok(result.submitted && result.architecture_recorded);
    const line = telemetry.finish(result);
    assert.equal(line.handoffs, 1);
    assert.equal(line.main_compactions, 1);
    assert.equal(line.team_compactions, 2);
    assert.equal(line.main_input_tokens, 410);
    assert.equal(line.main_peak_input_tokens, 180);
    assert.equal(line.main_window_tokens, 32000);
    assert.equal(line.helper_peak_input_tokens, 55);
    assert.equal(line.helper_input_tokens, 55);
    assert.equal(line.team_input_tokens, 465);
    assert.equal(line.main_output_tokens, 22);
    assert.equal(line.helper_output_tokens, 5);
    assert.equal(line.team_output_tokens, 27);
    assert.equal(line.cached_input_tokens, 4);
    assert.equal(line.protocol_deviation, '');
    assert.equal(read(dir, 'note-1-research.md'), 'Obsolete finding.');
    const log = events(dir);
    assert.deepEqual(log.filter(e => e.type === 'handoff').map(e => [e.from, e.to, e.saved_kinds]),
      [['lead-research', 'lead', ['research']]]);
    assert.ok(log.filter(e => e.type === 'worker_start').every(e => e.requested_trigger_tokens === 18500));
    assert.equal(read(dir, 'usage_events.csv').trim().split('\n').length, 7);
  });
}

test('three helpers overlap, snapshots stay private and a conflict rejects the entire patch',
  {timeout: 10000}, async () => {
    const {deliverWith, telemetry, workspace, dir} = attempt({setup: 'guided'});
    const started = Promise.withResolvers();
    const extras = 'pilotapp/extras.py';
    const regression = 'pilotapp/test_widget.py';
    const checkLog = [];
    let active = 0;
    const result = await deliverWith(async ({workerId, call, instructions}) => {
      telemetry.usage(workerId, usage(50));
      assert.ok(instructions.includes(map));
      if (workerId !== 'lead') {
        if (++active === 3) started.resolve();
        await started.promise;
        assert.match(await call('read_notes'), /Preserve the widget/);
        if (workerId === 'helper-3') {
          await assert.rejects(call('write_file', {path: source, content: 'invalid'}), /Unavailable/);
          await call('read_file', {path: source, start: 2, end: 4});
          await call('read_file', {path: 'guides/topic.md'});
          return 'Read only.';
        }
        if (workerId === 'helper-2') {
          // Deliberately order the non-conflicting file before the conflicting one.
          await call('write_file', {path: extras, content: '# private'});
        }
        await call('edit_file', {path: source, old_text: 'one', new_text: workerId});
        assert.equal(await call('run_checks', {label: 'pilotapp.tests'}), 'PASS');
        return 'Builder ready.';
      }
      assert.match(await call('assign_helpers', {jobs: [builder]}), /Save the design/);
      assert.match(await call('assign_helpers', {jobs: Array(4).fill(scout)}), /one to three/);
      assert.match(await call('run_checks', {label: 'other.tests'}), /pilotapp test label/);
      await call('read_file', {path: source, end: 3});
      await call('save_note', design);
      const batch = call('assign_helpers', {jobs: [builder, builder, scout]});
      assert.match(await call('assign_helpers', {jobs: [scout]}), /single batch/);
      const reports = JSON.parse(await batch);
      assert.deepEqual(reports.map(r => r.files), [[source], [extras, source], []]);
      assert.equal(workspace.get(source), original);
      assert.equal(workspace.get(extras), undefined);
      assert.match(await call('integrate', {worker_id: 'helper-1'}), /^Integrated/);
      assert.match(await call('integrate', {worker_id: 'helper-1'}), /unmerged builder/);
      assert.match(await call('integrate', {worker_id: 'helper-2'}), /Merge conflict/);
      assert.match(await call('helper_patch', {worker_id: 'helper-2'}), /helper-2/);
      assert.equal(workspace.get(extras), undefined);
      assert.match(await call('read_file', {path: source}), /helper-1/);
      await call('write_file', {path: regression, content: '# synthetic test'});
      await call('run_checks');
      return 'Integrated the first patch.';
    }, (snapshot, label, id) => {
      checkLog.push([id, label]);
      assert.ok(snapshot.get(source).includes(id === 'lead' ? 'helper-1' : id));
      assert.equal(snapshot.get(extras), id === 'helper-2' ? '# private' : undefined);
      snapshot.call('write_file', {path: source, content: '# temporary'}, {write: true});
      return 'PASS';
    });
    assert.deepEqual(checkLog.sort(), [['helper-1', 'pilotapp.tests'], ['helper-2', 'pilotapp.tests'],
      ['lead', 'pilotapp']]);
    assert.ok(result.submitted && result.regression_added);
    assert.equal(workspace.get(source), original.replace('one', 'helper-1'));
    assert.deepEqual(JSON.parse(read(dir, 'changes.json')), workspace.diff());
    const line = telemetry.finish(result);
    assert.equal(line.max_parallel_helpers, 3);
    assert.equal(line.helpers_launched, 3);
    assert.equal(line.repeat_lines, 2);
    assert.equal(line.lead_scout_overlap_lines, 2);
    assert.equal(line.guides_opened, 1);
    assert.ok(line.first_patch_ms <= line.submission_ms && line.submission_ms <= line.wall_ms);
    const log = events(dir);
    const starts = log.filter(e => e.type === 'worker_start' && e.parent_id === 'lead');
    assert.equal(starts.length, 3);
    assert.ok(starts.at(-1).event_no < log.find(e => e.type === 'worker_end').event_no);
    assert.deepEqual(log.filter(e => ['integration', 'conflict'].includes(e.type)).map(e => e.child),
      ['helper-1', 'helper-2']);
  });

test('workspace protects fixed modules and materializes edits only into a fresh copy', () => {
  const {workspace, dir} = attempt();
  const {checkout} = fixtures.original;
  const write = (path, content) => workspace.call('write_file', {path, content}, {write: true});
  for (const path of ['pilotapp/settings.py', 'pilotapp/models.py', 'pilotapp/tests.py',
    'pilotapp/Tests.py', 'pilotapp/../widget.py', 'other/widget.py']) {
    assert.throws(() => write(path, '# forbidden'), /Protected file|case conflicts|portable/);
  }
  assert.throws(() => workspace.call('edit_file',
    {path: source, old_text: '#', new_text: '##'}, {write: true}), /exactly once/);
  assert.deepEqual(workspace.diff(), []);
  write(source, '# revised');
  const fork = workspace.fork();
  write(source, '# second revision');
  assert.equal(fork.get(source), '# revised');
  assert.throws(() => workspace.merge(fork.fork()), /direct fork/);
  const nested = 'pilotapp/widgets/extra.py';
  write(nested, '# new');
  assert.throws(() => workspace.materialize(checkout), /fresh copy/);
  cpSync(join(checkout, 'pilotapp'), join(dir, 'pilotapp'), {recursive: true});
  workspace.materialize(dir);
  assert.equal(read(dir, source), '# second revision');
  assert.equal(read(dir, nested), '# new');
  assert.equal(read(checkout, source), original);
});

test('lookup history preserves empty and failed reads, search positions and versioned line counts', () => {
  const {workspace, telemetry, dir} = attempt();
  telemetry.start('lead', {role: 'lead', stage: 'research', root_map_loaded: false});
  const record = {source: details => telemetry.source('lead', details)};
  const lookup = args => workspace.call('read_file', args, record);
  lookup({path: source});
  lookup({path: source, start: 2, end: 3});
  lookup({path: source, start: 3, end: 3});
  lookup({path: source, start: 50});
  assert.throws(() => lookup({path: 'missing.py'}), /No repository text/);
  assert.throws(() => lookup({path: source, start: 0}), /Invalid argument/);
  workspace.call('search_repo', {query: 'TWO', prefix: 'pilotapp/'}, record);
  workspace.call('search_repo', {query: 'no,"match"'}, record);
  workspace.call('write_file', {path: source, content: original + '# five\n'}, {write: true});
  lookup({path: source});
  telemetry.usage('lead', usage(50));
  telemetry.end('lead', 'completed');
  const line = telemetry.finish();
  assert.equal(line.source_calls, 9);
  assert.equal(line.repeat_lines, 3);
  assert.equal(line.lead_scout_overlap_lines, 0);
  const calls = events(dir).filter(e => e.type === 'source');
  assert.deepEqual(calls.map(c => c.status),
    ['ok', 'ok', 'ok', 'empty', 'missing', 'error', 'ok', 'empty', 'ok']);
  assert.deepEqual(calls[6].excerpts, [
    {path: source, source_revision: calls[0].source_revision, start_line: 2, end_line: 2},
  ]);
  assert.notEqual(calls[0].source_revision, calls.at(-1).source_revision);
  const csv = read(dir, 'source_calls.csv');
  assert.ok(csv.includes('"' + calls[7].args_json.replaceAll('"', '""') + '"'));
  assert.ok(!csv.includes('# three'));
});

test('a failed builder cannot contribute a patch and missing usage stays blank', async () => {
  const {deliverWith, telemetry, workspace, dir} = attempt();
  const result = await deliverWith(async ({workerId, call}) => {
    if (workerId === 'helper-1') {
      await call('write_file', {path: source, content: '# incomplete'});
      throw Error('Simulated worker failure');
    }
    telemetry.usage(workerId, usage(35));
    await call('save_note', design);
    const reports = await call('assign_helpers', {jobs: [builder]});
    assert.deepEqual(JSON.parse(reports), [{worker_id: 'helper-1', status: 'failed'}]);
    assert.match(await call('integrate', {worker_id: 'helper-1'}), /unmerged builder/);
    return 'No patch.';
  });
  assert.equal(result.submitted, false);
  assert.deepEqual(workspace.diff(), []);
  const line = telemetry.finish({status: 'no_submission'});
  assert.equal(line.protocol_deviation, 'incomplete_usage');
  assert.equal(line.main_input_tokens, 35);
  for (const field of ['helper_input_tokens', 'team_input_tokens', 'helper_peak_input_tokens',
    'helper_output_tokens', 'team_output_tokens', 'cached_input_tokens']) assert.equal(line[field], '');
  assert.match(read(dir, 'workers.csv'), /helper-1,lead,builder,.*?,failed\r\n/);
});

for (const metric of ['input', 'output']) {
  test(`the shared ${metric} limit fires once and preserves interrupted workers and late usage`, () => {
    const alerts = [];
    const limits = {input: 1000, output: 1000, [metric]: metric === 'input' ? 100 : 10};
    const {telemetry, dir} = attempt({limits, onLimit: reason => alerts.push(reason)});
    telemetry.start('lead', {role: 'lead', stage: 'research', root_map_loaded: false});
    telemetry.start('scout', {role: 'researcher', parent_id: 'lead', stage: 'research', root_map_loaded: false});
    telemetry.usage('lead', usage(60, 6));
    assert.deepEqual(alerts, []);
    telemetry.usage('scout', usage(40, 4));
    assert.deepEqual(alerts, [metric + '_token_limit']);
    telemetry.usage('lead', usage(20, 2));
    const line = telemetry.finish({status: alerts[0]});
    assert.equal(alerts.length, 1);
    assert.equal(line.team_input_tokens, 120);
    assert.equal(line.team_output_tokens, 12);
    assert.deepEqual(events(dir).filter(e => e.type === 'worker_end').map(e => e.status),
      ['interrupted', 'interrupted']);
    assert.throws(() => telemetry.event('late'), /already closed/);
  });
}
