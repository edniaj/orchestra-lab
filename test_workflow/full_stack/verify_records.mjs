// Read-only audit of the December 24 block. No runner, exporter or participant code is loaded.
// node test_workflow/full_stack/verify_records.mjs [--final] [--snapshot]
import {createHash} from 'node:crypto';
import {existsSync, readFileSync, readdirSync, statSync} from 'node:fs';
import {join} from 'node:path';
import {isDeepStrictEqual} from 'node:util';

const flags=process.argv.slice(2),final=flags.includes('--final');
if(flags.some(f=>!['--final','--snapshot'].includes(f)))throw Error('Use --final and/or --snapshot');
const here = import.meta.dirname, root = join(here, 'results');
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const json = path => JSON.parse(readFileSync(path, 'utf8'));
const sorted = values => [...values].sort();
const requireThat = (ok, what) => { if (!ok) throw Error(what) };
const same = (actual, expected, what) => requireThat(isDeepStrictEqual(actual, expected), what);
function match(record, fields, label) {
  for (const [key, value] of Object.entries(fields)) same(record[key], value, label + '.' + key);
}
function error(message) { console.error('ERROR', message); process.exitCode = 1 }
function pending(message) { if (final) error(message); else console.warn('WARN', message) }

const bytes = readFileSync(join(root, 'protocol.json'));
same(sha(bytes), '8b16d83f76879457b67167062b98836ec95edf0591076f42a3e0cee9adede100', 'Protocol SHA-256');
const {packages, arms, hashes} = JSON.parse(bytes);
for (const [name, hash] of Object.entries(hashes)) {
  const saved=flags.includes('--snapshot')&&['../../orchestra/agents.mjs','../../orchestra/contract.mjs','../../orchestra/skills.mjs','../../orchestra/run.mjs'].includes(name);
  const file=saved?join(here,'snapshot',name.slice(6)+'.txt'):join(here,name);
  if(saved)console.log('Checking original archived bytes for '+name);
  if (sha(readFileSync(file)) !== hash) error('Frozen file changed ' + name);
}
const manifest = json(join(here, 'missions.json'));
const slots = packages.flatMap(p => arms.map(arm => p.id + '-' + arm));
same(new Set(slots).size, 18, 'Expected six missions by three arms');
same(sorted(manifest.proposed_slots.map(s => s.mission + '-' + s.arm)), sorted(slots), 'Slot inventory');
for (const item of readdirSync(root, {withFileTypes:true})) {
  if (item.isDirectory() && !slots.includes(item.name)) error('Unexpected slot directory ' + item.name);
}

// Mirror only the evidence rules in tryton_v3/{harness,grade}.py and opus/regression_v2.py.
// A fixture setup error can leave unrun methods marked as passes in the raw driver.
function ids(run, status) {
  if (!run?.complete) return new Set();
  const blocked = run.checks.map(c => /^setUp(?:Class|Module) \((.+)\)$/.exec(c.id)?.[1]).filter(Boolean);
  return new Set(run.checks.filter(c => c.status === status &&
    !blocked.some(prefix => c.id.startsWith(prefix + '.'))).map(c => c.id));
}
function suite(run, kind, required) {
  match(run, {kind, process_error:false}, kind);
  const names = run.checks.map(c => c.id);
  same(new Set(names).size, names.length, kind + ' duplicate IDs');
  for (const c of run.checks) requireThat(typeof c.id === 'string' &&
    ['pass','fail','error','skip','expected_failure','unexpected_success'].includes(c.status), kind + ' outcome');
  requireThat(typeof run.complete === 'boolean', kind + ' completeness');
  if (required && run.complete) {
    const supplied = kind === 'private' ? names : names.filter(n => n.startsWith('public.'));
    same(sorted(supplied), sorted(required.checks.map(c => c.id)), kind + ' control coverage');
  }
  const green = run.complete && names.length > 0 && run.checks.every(c => c.status === 'pass');
  same(run.passed, green, kind + ' raw verdict');
  return green;
}
function verifyGrade(g, result, fixture) {
  const {submitted, changes, id} = result, v = g.regression_v2;
  const pub = suite(g.public, 'public', fixture.controls['reference-visible']);
  const priv = suite(g.private, 'private', fixture.controls.reference);
  const tests = changes.filter(e => e.before === null && /^exchange\/test_\w+\.py$/.test(e.path));
  const files = Object.fromEntries(tests.map(t => [t.path, t.after]));
  const modules = Object.keys(files).map(p => p.slice(0, -3).replace('/', '.') + '.');
  const faults = Object.keys(fixture.controls).filter(k => /^fault-\d+$/.test(k)).map(k => k.replace('-', '_'));
  same(sorted(Object.keys(v.controls)), tests.length ? ['alternate','reference'] : [], 'Replay controls');
  same(sorted(Object.keys(v.mutants)), tests.length ? sorted(faults) : [], 'Replay faults');
  if (tests.length) suite(g.regressions, 'regressions');
  else same(g.regressions, null, 'Unexpected starter replay');
  for (const run of [...Object.values(v.controls), ...Object.values(v.mutants)]) suite(run, 'regressions');
  const passed = g.public.checks.filter(c => c.status === 'pass' && c.id.startsWith('exchange.test_'));
  const candidates = passed.map(c => c.id).filter(name => modules.some(prefix => name.startsWith(prefix)));
  const initial = ids(g.regressions, 'fail');
  const starter = candidates.filter(name => initial.has(name));
  const controls = Object.values(v.controls).map(run => ids(run, 'pass'));
  const portable = candidates.filter(name => controls.every(control => control.has(name)));
  const hits = {};
  for (const [fault, run] of Object.entries(v.mutants)) {
    const failed = ids(run, 'fail');
    hits[fault] = sorted(portable.filter(name => failed.has(name)));
  }
  const mutants = new Set(Object.values(hits).flat()), detects = !!(starter.length || mutants.size);
  match(v, {mission:id, fingerprint:fixture.fixture, test_fingerprint:sha(JSON.stringify(files, sorted(Object.keys(files)))),
    final_ids:sorted(candidates), starter_ids:sorted(starter), portable_ids:sorted(portable), mutant_ids:sorted(mutants),
    starter_detects:!!starter.length, mutant_detects:!!mutants.size, detected_by_fault:hits, detects}, 'regression_v2');
  const checks = [...g.public.checks, ...g.private.checks];
  const green = checks.filter(c => c.status === 'pass').length;
  const diagnostic = pub && priv && detects;
  match(g, {submitted, detects, regression_detects:detects, regression_added:!!passed.length,
    checks_passed:green, checks_failed:checks.length - green, faults_total:faults.length,
    faults_detected:Object.values(hits).filter(names => names.length).length,
    diagnostic_pass:diagnostic, one_shot_pass:submitted && diagnostic}, 'grade');
  requireThat(Number.isSafeInteger(g.verification_ms) && g.verification_ms >= 0, 'Missing verification time');
}

// Snapshot the exports first. Records are published atomically in assignment, result, grade order.
function csv(name, key, keys) {
  const path = join(root, name);
  if (!existsSync(path)) { pending('Missing ' + name); return }
  const time = statSync(path).mtimeMs;
  const [header, ...lines] = readFileSync(path, 'utf8').trimEnd().split(/\r?\n/);
  const fields = header.split(','), rows = new Map();
  for (const line of lines) {
    const cells = [...(line + ',').matchAll(/(?:"((?:[^"]|"")*)"|([^",]*)),/g)]
      .map(m => m[1]?.replaceAll('""','"') ?? m[2]);
    same(cells.length, fields.length, name + ' column count');
    const row = Object.fromEntries(fields.map((k,i) => [k, cells[i]]));
    requireThat(!rows.has(row[key]), name + ' duplicate ' + row[key]);
    rows.set(row[key], row);
  }
  same(sorted(rows.keys()), sorted(keys), name + ' inventory');
  return {time, rows};
}
const scorecard = csv('scorecard.csv', 'slot', slots), summary = csv('by_arm.csv', 'arm', arms);
const rows = [], snapshots = [];
function compare(actual, fields, label) {
  const bad = Object.keys(fields).filter(k => actual[k] !== String(fields[k] ?? ''));
  if (bad.length) error(label + ' mismatch in ' + bad.join(', '));
}
function inspect(pkg, arm, mission, fixture) {
  const {id, revision, request, limits} = pkg, slot = id + '-' + arm;
  const model = arm === 'pstack' ? 'claude-opus-5-6' : pkg.model;
  const identity = {id, arm, revision, request_sha256:request, limits, title:mission.title, model};
  const paths = ['assignment','result','grade'].map(n => join(root, slot, n + '.json'));
  // Read newest first to avoid seeing a grade without its result during a write.
  const [g,r,a] = [...paths].reverse().map(p => {
    if (!existsSync(p)) return;
    const record = json(p);
    requireThat(record && typeof record === 'object' && !Array.isArray(record), 'Invalid record ' + p);
    return record;
  });
  requireThat((!g || r) && (!r || a), 'Orphaned grade or result');
  if (a) {
    match(a, identity, 'assignment');
    same(sha(a.prompt), request, 'Prompt hash');
    requireThat(Number.isFinite(Date.parse(a.started)), 'Start time');
  }
  if (r) {
    match(r, {...identity, started:a.started}, 'result');
    requireThat(Number.isSafeInteger(r.elapsed_ms) && r.elapsed_ms >= 0, 'Elapsed time');
    requireThat(Array.isArray(r.changes) && typeof r.report === 'string', 'Missing candidate or report');
    same(new Set(r.changes.map(c => c.path)).size, r.changes.length, 'Duplicate change');
    const submitted = r.status === (arm === 'orchestra' ? 'delivered' : 'submitted');
    same(r.submitted, submitted, 'Submission flag');
    if (submitted) requireThat(r.cause === null && r.report.trim() && r.changes.length, 'Invalid submission');
    else requireThat(['task','budget','infrastructure'].includes(r.cause) &&
      ['failed','incomplete','blocked','stopped','error'].includes(r.status), 'Unknown failure');
    if (g) verifyGrade(g, r, fixture);
  }
  const row = project(identity, a, r, g);
  rows.push(row);
  if (row.outcome !== 'infrastructure' && !g) pending(slot + ' missing ' + (!a ? 'assignment' : !r ? 'result' : 'grade'));
  else if (!row.graded) console.log(slot, 'infrastructure, unscored');
  else console.log(slot, r.cause ? 'failed (' + r.cause + ')' : row.outcome, row.credited_faults + '/' + row.faults_total);
  if (!scorecard) return;
  const exported = scorecard.rows.get(slot);
  const depth = exported.started === 'false' ? 0 : !exported.status ? 1 : !exported.verification_ms ? 2 : 3;
  // An older export must still match every field at that earlier stage. Allow one
  // second for export to read the records and publish its CSV while a job ends.
  let snapshot = row;
  if (depth < [a,r,g].filter(Boolean).length && statSync(paths[depth]).mtimeMs >= scorecard.time - 1000) {
    pending(slot + ' newer than scorecard.csv');
    snapshot = project(identity, ...[a,r,g].slice(0, depth));
  }
  snapshots.push(snapshot);
  compare(exported, snapshot, slot + ' scorecard.csv');
}
function project({id,arm,title}, a, r, g) {
  const offline = r?.cause === 'infrastructure', graded = !!g && !offline;
  const pass = offline ? null : r?.submitted === false ? false : g?.one_shot_pass;
  const outcome = !a ? 'pending' : !r ? 'started' : offline ? 'infrastructure' :
    !r.submitted ? 'failed' : !g ? 'awaiting grade' : pass ? 'pass' : 'fail';
  return {slot:id + '-' + arm, mission:id, title, arm, model:a?.model, outcome, started:!!a,
    status:r?.status, cause:r?.cause, submitted:r?.submitted, graded, one_shot_pass:pass,
    faults_detected:graded ? g.faults_detected : null, faults_total:graded ? g.faults_total : null,
    credited_faults:graded ? r.submitted ? g.faults_detected : 0 : null,
    grader_pass:g?.diagnostic_pass, public_pass:g?.public.passed, private_pass:g?.private.passed,
    regression_added:g?.regression_added, regression_detects:g?.regression_detects,
    checks_passed:g?.checks_passed, checks_failed:g?.checks_failed, files_changed:r?.changes.length,
    report_present:r && !!r.report.trim(), elapsed_ms:r?.elapsed_ms, verification_ms:g?.verification_ms,
    verified_ms:pass ? r.elapsed_ms + g.verification_ms : null};
}

for (const pkg of packages) {
  const m = manifest.missions.find(m => m.id === pkg.id);
  same(pkg.participant, m.participant_sha256, pkg.id + ' participant pin');
  const fixture = json(join(here, '../experiment_2/workflow_' + m.cohort, 'checks/validated', m.domain + '.json'));
  same(fixture.mission, m.domain, pkg.id + ' control domain');
  for (const arm of arms) {
    try { inspect(pkg, arm, m, fixture) }
    catch (e) { error(pkg.id + '-' + arm + ' ' + e.message) }
  }
}
const matches = list => packages.filter(p => list.filter(r => r.mission === p.id && r.graded).length === arms.length);
const count = (group, field, value=true) => group.filter(r => r[field] === value).length;
const total = (group, field) => group.length ? group.reduce((sum,r) => sum + r[field], 0) : null;
if (summary && snapshots.length === 18) for (const arm of arms) {
  if (summary.time < scorecard.time || scorecard.time !== statSync(join(root,'scorecard.csv')).mtimeMs) {
    pending('Exports changed during comparison. Check both CSVs together on the next run.');
    break;
  }
  const group = snapshots.filter(r => r.arm === arm), graded = group.filter(r => r.graded);
  const paired = group.filter(r => matches(snapshots).some(p => p.id === r.mission));
  const passes = count(group,'one_shot_pass'), failed = count(group,'one_shot_pass',false);
  const fields = {planned:group.length, started:count(group,'started'), submitted:count(group,'submitted'),
    graded:graded.length, passes, failed, unresolved:group.length - passes - failed,
    faults_detected:total(graded,'credited_faults'), faults_total:total(graded,'faults_total'),
    matched:paired.length, matched_passes:count(paired,'one_shot_pass'),
    matched_faults:total(paired,'credited_faults'), matched_faults_total:total(paired,'faults_total')};
  compare(summary.rows.get(arm), fields, arm + ' by_arm.csv');
}
const scored = count(rows,'graded'), infra = count(rows,'outcome','infrastructure');
const passed = count(rows,'one_shot_pass');
console.log(`${scored + infra}/18 terminal, ${passed} passed, ${scored - passed} failed, ${infra} infrastructure, ${18 - scored - infra} missing or invalid. ${matches(rows).length} matched missions.`);
