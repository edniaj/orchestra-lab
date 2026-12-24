import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {
  existsSync, mkdirSync, mkdtempDisposableSync, readdirSync, readFileSync, symlinkSync, writeFileSync, unlinkSync,
} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import {frame} from './agents.mjs';
import {notes} from './notes.mjs';
import {createRun, readState, recording} from './records.mjs';

const temp = () => mkdtempDisposableSync(join(tmpdir(), 'orchestra records-'));
const cli = fileURLToPath(new URL('../orchestra.mjs', import.meta.url));
const request = {
  request: 'Show historical forecasts.', corrections: ['Include CSV.', 'Use publication date.'],
  model: 'fake', effort: 'medium',
};

// Run the actual entry point without granting permission to start a model process.
function command(cwd, action, arg) {
  const flags = ['--permission', '--allow-fs-read=*'];
  if (action === 'resume') flags.push('--allow-fs-write=' + cwd);
  const result = spawnSync(process.execPath, [...flags, cli, action, arg],
    {cwd, encoding: 'utf8', windowsHide: true, timeout: 10000});
  if (result.error) throw result.error;
  return result;
}

function start(root) {
  const repo = join(root, 'target');
  mkdirSync(repo);
  return createRun({...request, repo}, join(root, 'runs'));
}

test('framing preserves owner corrections in order and has no repository tools', async () => {
  const answer = await frame({run({prompt, instructions, tools, call}) {
    assert.equal(prompt, 'Show historical forecasts.\n\nOwner correction\nInclude CSV.\n\nOwner correction\nUse publication date.');
    assert.ok(instructions.includes(notes('frame')));
    assert.deepEqual(tools, []);
    assert.throws(() => call('read_file', {path: 'README.md'}), /No project access/);
    return 'Confirm Wednesday should show Monday’s forecast.';
  }}, {...request, repo: 'private project path'});
  assert.equal(answer, 'Confirm Wednesday should show Monday’s forecast.');
});

test('CLI stops an unconfirmed brief before resolving the repository', () => {
  using root = temp();
  writeFileSync(join(root.path, 'brief.json'), '\uFEFF' + JSON.stringify({...request, repo: 'missing'}));
  const result = command(root.path, 'run', 'brief.json');
  assert.equal(result.status, 1);
  assert.match(result.stderr, /Confirm or correct/);
});

test('evidence cannot be created in the target, even through a junction or symlink', () => {
  using root = temp();
  const repo = join(root.path, 'target'), alias = join(root.path, 'alias');
  mkdirSync(repo);
  symlinkSync(repo, alias, process.platform === 'win32' ? 'junction' : 'dir');
  for (const path of [repo, join(repo, 'runs'), join(alias, 'new', 'runs')]) {
    assert.throws(() => createRun({repo}, path), /outside the target/);
    assert.deepEqual(readdirSync(repo), []);
  }
});

test('abrupt writer exit preserves the last checkpoint and blocks a second writer until lock removal',()=>{
  using root=temp();
  const dir=start(root.path);
  const code=[
    'import {recording,readState} from '+JSON.stringify(new URL('./records.mjs',import.meta.url).href)+';',
    'const writer=recording(process.cwd());',
    'writer.save({...readState(process.cwd()),phase:"plan",research:"verified facts"});',
    'process.exit(90);',
  ].join('\n');
  const child=spawnSync(process.execPath,['--input-type=module','-e',code],{cwd:dir,windowsHide:true});
  assert.equal(child.status,90,child.stderr?.toString());
  const lock=join(dir,'active');
  assert.equal(readFileSync(lock,'utf8'),String(child.pid));
  assert.throws(()=>recording(dir),{code:'EEXIST'});
  assert.equal(readState(dir).research,'verified facts');
  // Only our disposable fixture, after spawnSync confirmed the writer exited.
  unlinkSync(lock);
  const next=recording(dir);
  try{assert.equal(readState(dir).phase,'plan')}finally{next.close()}
});

test('a patch without a delivery receipt is isolated before resuming a review',()=>{
  using root=temp();
  const dir=start(root.path),writer=recording(dir);
  try{writer.save({...readState(dir),phase:'verify'});}finally{writer.close()}
  const path=join(dir,'changes.patch');
  writeFileSync(path,'torn delivery');
  const next=recording(dir);
  try{next.save({...readState(dir),phase:'blocked'});}finally{next.close()}
  assert.equal(existsSync(path),false);
  const saved=readdirSync(dir).find(p=>p.startsWith('unconfirmed-'));
  assert.equal(readFileSync(join(dir,saved),'utf8'),'torn delivery');
});

test('a single writer holds the run lock while CLI status stays readable', () => {
  using root = temp();
  const dir = start(root.path);
  const state = readState(dir);
  assert.equal(state.phase, 'ready');
  assert.deepEqual(state.sources.research.map(s => s.key), ['pstack/guard']);
  const writer = recording(dir);
  try {
    writer.save({...state, phase: 'research'});
    assert.throws(() => recording(dir), {code: 'EEXIST'});
    const attempt = command(dir, 'resume', '.');
    assert.equal(attempt.status, 1);
    assert.match(attempt.stderr, /EEXIST|active/);
    const result = command(dir, 'status', '.');
    assert.equal(result.status, 0, result.stderr);
    assert.equal(JSON.parse(result.stdout).phase, 'research');
    assert.throws(() => recording(dir), {code: 'EEXIST'});
  } finally { writer.close(); }
  const resumed = recording(dir);
  try { resumed.save({...state, phase: 'plan'}); }
  finally { resumed.close(); }
  const events = readFileSync(join(dir, 'events.jsonl'), 'utf8').trim().split('\n').map(JSON.parse);
  assert.deepEqual(events.map(row => row.phase), ['research', 'plan']);
  assert.notEqual(events[0].session, events[1].session);
});

test('status reports a saved delivery without raw logs and rejects an altered patch', () => {
  using root = temp();
  const dir = start(root.path), file = join(dir, 'changes.patch');
  const patch = Buffer.from('+90\n');
  const check = {id: 0, stage: 'integrated', code: 0, revision: 'after', output: 'private check output'};
  const writer = recording(dir);
  try {
    writer.check(check);
    writer.deliver(patch);
    assert.equal(existsSync(file), false);
    writer.save({...readState(dir), phase: 'delivered', base: 'before', revision: 'after',
      changes: [['screen', 'OTA='], ['old', null]], results: [check]});
  } finally { writer.close(); }
  assert.deepEqual(readFileSync(file), patch);
  assert.equal(JSON.parse(readFileSync(join(dir, 'checks.jsonl'), 'utf8')).output, check.output);
  const result = command(dir, 'status', '.');
  assert.equal(result.status, 0, result.stderr);
  assert.deepEqual(JSON.parse(result.stdout), {
    phase: 'delivered', source: 'before', revision: 'after', changed: ['screen', 'old'],
    checks: [{id: 0, code: 0}], patch: 'changes.patch',
  });
  const resume = command(dir, 'resume', '.');
  assert.equal(resume.status, 1);
  assert.match(resume.stderr, /finished/);
  assert.equal(existsSync(join(dir, 'active')), false);
  writeFileSync(file, '+91\n');
  const changed = command(dir, 'status', '.');
  assert.equal(changed.status, 1);
  assert.equal(changed.stdout, '');
  assert.match(changed.stderr, /patch changed/i);
});
