// Offline on the benchmark host. No live model, no writes to archived runs.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {readFileSync} from 'node:fs';
import {join, resolve} from 'node:path';
import {test} from 'node:test';
import {checkPublic, grade, loadMission} from './grader.mjs';

const manifest = JSON.parse(readFileSync(join(import.meta.dirname, 'missions.json')));
const python = resolve(import.meta.dirname, '../../.benchmarks/opus-env/Scripts/python.exe');
const host = {skip:(process.platform !== 'win32' || process.env.ORCHESTRA_LAB_HOST !== '1') && 'Requires Windows AppContainer and original benchmark fixture'};
const replay = {skip:host.skip || (process.env.FULL_STACK_REPLAY !== '1' &&
  'Set FULL_STACK_REPLAY=1 for multi-minute offline grading of archived patches')};

function archived({cohort, id}) {
  const path = resolve(import.meta.dirname, '../experiment_2/progressive', cohort, 'results/evidence.zip');
  const extract = `
import hashlib, json, sys, zipfile
with zipfile.ZipFile(sys.argv[1]) as z:
    hashes = json.loads(z.read('sha256.json'))
    def load(name):
        key = sys.argv[2] + '/' + name + '.json'
        data = z.read(key)
        if hashlib.sha256(data).hexdigest() != hashes[key]:
            raise ValueError('Archived evidence changed')
        return json.loads(data)
    print(json.dumps([load('changes'), load('evaluation')]))
`;
  return JSON.parse(execFileSync(python, ['-I', '-B', '-c', extract, path, id + '-1-A'],
    {windowsHide:true, maxBuffer:16 * 1024 * 1024}));
}

test('rejects invalid mission and release before dispatch', async () => {
  assert.throws(() => loadMission('F07'), /Unknown mission/);
  await assert.rejects(checkPublic({id:'F01'}, 0, []), /Invalid release/);
  await assert.rejects(grade({id:'F01'}, [{path:'handoff/intake.py', after:'bad'}]), /Invalid source edit/);
});

test('all six plain checkouts match the verified participant packages and contain four releases', host, () => {
  let faults = 0;
  for (const row of manifest.missions) {
    const m = loadMission(row.id);
    assert.equal(m.participant_sha256, row.participant_sha256);
    assert.equal(m.source_hash, manifest.catalog.sha256);
    assert.equal(Object.keys(m.library).length, manifest.catalog.files);
    assert.deepEqual(Object.keys(m.starter).sort(), row.starter);
    assert.deepEqual(m.updates.map(files => Object.keys(files).sort()), row.releases);
    assert.equal(m.briefs.length, 4);
    assert(!Object.keys(m.library).some(path => /\/(?:DIRECTORY|AGENTS)\.md$/.test(path)));
    for (const key of ['map', 'guides', 'hidden', 'reference', 'alternate', 'mutants', 'research'])
      assert(!Object.hasOwn(m, key));
    faults += m.faults_total;
  }
  assert.equal(faults, 100);
  const first = loadMission('F01');
  first.library.extra = first.updates[0].extra = first.limits.extra = 'unshared';
  const fresh = loadMission('F01');
  assert(!fresh.library.extra && !fresh.updates[0].extra && !fresh.limits.extra);
});

test('public checks distinguish the known sales failure from passing starters without host paths', host, async () => {
  const checks = await Promise.all([
    ...manifest.missions.map(({id}) => checkPublic(loadMission(id), 4, [])),
    checkPublic(loadMission('F01'), 1,
      [{path:'exchange/test_unloadable.py', before:null, after:'def syntax error'}]),
    checkPublic(loadMission('F05'), 2,
      [{path:'exchange/test_probe.py', before:null, after:
        'import unittest\nclass Probe(unittest.TestCase):\n    def test_failure(self): self.fail("probe failed")\n'}]),
  ]);
  for (const [i, result] of checks.entries()) {
    assert.deepEqual(Object.keys(result).sort(), ['code', 'output']);
    if (manifest.missions[i]) {
      assert.equal(result.code, manifest.missions[i].id === 'F02' ? 1 : 0);
      assert.match(result.output, /public\.test_legacy/);
    } else assert.equal(result.code, 1);
    assert.doesNotMatch(result.output, /orchestra-2412|[a-z]:[\\/]|hidden[.\\/]|fault_\d|(?:isolated|check_driver)\.py/i);
  }
  assert.match(checks[1].output, /test_partial_return.*FAIL/);
  assert.match(checks[6].output, /test_unloadable\.py[\s\S]*SyntaxError/);
  assert.match(checks[7].output, /AssertionError: probe failed/);
});

test('replays an archived first attempt through the original suites, controls and seeded faults', replay, async () => {
  const m = loadMission('F01');
  const [changes, original] = archived(m);
  const result = await grade(m, changes);
  assert.equal(result.one_shot_pass, true);
  for (const key of ['public', 'private', 'regressions'])
    assert.deepEqual(result[key].checks, original[key].checks);
  for (const key of ['starter_ids', 'portable_ids', 'mutant_ids', 'detected_by_fault'])
    assert.deepEqual(result.regression_v2[key], original.regression_v2[key]);
  assert.equal(result.checks_failed, 0);
  assert.equal(result.faults_total, 16);
  assert.equal(result.faults_detected,
    Object.values(original.regression_v2.detected_by_fault).filter(ids => ids.length).length);
});

test('a correct implementation without submitted regression tests fails the final gate', replay, async () => {
  const m = loadMission('F04');
  const [changes] = archived(m);
  const result = await grade(m, changes.filter(c => !c.path.startsWith('exchange/')));
  assert(result.public.passed && result.private.passed);
  assert.equal(result.one_shot_pass, false);
  assert.equal(result.detects, false);
  assert.equal(result.faults_detected, 0);
  assert.equal(result.faults_total, 17);
});
