// Offline inventory only. Each cohort loads its own Python study module.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {readFileSync, statSync, writeFileSync} from 'node:fs';
import {join, resolve} from 'node:path';

const mode = process.argv[2] ?? '--check';
assert(process.argv.length <= 3 && ['--write', '--check'].includes(mode), 'Use --check or --write');
const root = resolve(import.meta.dirname, '../..');
const output = join(import.meta.dirname, 'missions.json');
const experiment = 'test_workflow/experiment_2';
const file = path => {
  assert(statSync(join(root, path)).isFile(), 'Missing file ' + path);
  return path;
};
const read = path => readFileSync(join(root, path));
const lock = file(experiment + '/tryton_v3/catalog.lock.json');
const pin = JSON.parse(read(lock));
const catalog = file('.benchmarks/tryton-v3/catalog.json');
const bytes = read(catalog);
assert.equal(bytes.length, pin.catalog_bytes);
assert.equal(createHash('sha256').update(bytes).digest('hex'), pin.catalog_sha256);
const count = Object.keys(JSON.parse(bytes)).length;
assert.equal(count, pin.tryton_files + pin.django_python_files + pin.django_checkout_tests_docs);

// The historical protocol's participants field hashes only starter, briefs and updates.
// Keep the hashes here so a rebuild detects drift without depending on old run directories.
const inputs = {
  F01: ['Stock assignments', 'f9ee14dc278b48ccd1bffe565f2e279e0423dad4d5b7bc2b4fce52555c00f550'],
  F02: ['Sales returns', 'ca3d463b5e33744dd4484c67798d154cdfda9e3f295f89ac545e56a64c0420e3'],
  F03: ['Project billing', 'a1bd1698a464195409761b8ebb3a8ef2d9f483aba4111a53cbfe53d9f97f3019'],
  F04: ['Cycle counting', 'c1066603cf4b95c32abe165f7b0cbb4bd6b7b88747c0a8744af06469e7953bd2'],
  F05: ['Campaign funding', 'b158bc70fdb349a9f72f27f395a824bf8321bec4a2075a7535f53aa53a7de0f3'],
  F06: ['Project forecasting', '4e4384308064d72eec4d236ee74594a3c585c8116757c421ca5d78c029205f90'],
};
const inspect = `
import json, sys
sys.path.insert(0, sys.argv[1])
import study
rows = []
for mission, domain in study.DOMAINS.items():
    p = study.participant(domain)
    if set(p) != {'starter', 'briefs', 'updates'} or not all(b.strip() for b in p['briefs']):
        raise ValueError('Unexpected participant package')
    rows.append(dict(id=mission, domain=domain, participant_sha256=study.h.signature(p),
                     starter=sorted(p['starter']), releases=[sorted(files) for files in p['updates']]))
print(json.dumps(rows))
`;
const python = file('.benchmarks/opus-env/Scripts/python.exe');
const sources = {}, privateGraders = {}, missions = [];
for (const cohort of ['v4', 'v5']) {
  const dir = experiment + '/workflow_' + cohort;
  sources[cohort] = {
    study: file(dir + '/study.py'),
    definitions: file(dir + '/missions.py'),
    schedule: file(experiment + '/progressive/' + cohort + '/schedule.csv'),
  };
  privateGraders[cohort] = file(dir + '/judge_' + cohort + '.py');
  const rows = JSON.parse(execFileSync(join(root, python), ['-I', '-B', '-c', inspect, join(root, dir)],
    {cwd: root, encoding: 'utf8', windowsHide: true}));
  for (const {id, domain, participant_sha256, starter, releases} of rows) {
    const [title, expected] = inputs[id];
    assert.equal(participant_sha256, expected, id + ' public inputs changed');
    assert.equal(releases.length, 4);
    assert(releases.every(paths => paths.length > 0));
    missions.push({id, title, cohort, domain, participant_sha256, starter, releases});
  }
}
assert.deepEqual(missions.map(m => m.id), Object.keys(inputs));
const revision = '200f83121db39557df1aaed3bd11738d6b4f2eff';
assert(read('workflow/decisions.md').toString().includes('cursor/plugins/blob/' + revision + '/pstack/'));
const arms = {
  codex: {label: 'Plain Codex', added_navigation: false},
  orchestra: {label: 'Orchestra', controller: file('orchestra/run.mjs')},
  pstack: {label: 'Full pstack', repository: 'https://github.com/cursor/plugins', path: 'pstack', revision},
};
const proposed_slots = missions.flatMap(({id}) => Object.keys(arms).map(arm =>
  ({id: 'full-stack-' + id + '-' + arm, mission: id, arm})));
assert.equal(new Set(proposed_slots.map(s => s.id)).size, 18);
const data = {
  status: 'prepared', live: false, baseline: 'codex', arms,
  catalog: {path: catalog, lock, sha256: pin.catalog_sha256, files: count},
  delivery: file('test_workflow/study_design/delivery.md'),
  sources, private_graders: privateGraders, missions, proposed_slots,
};
const serialized = JSON.stringify(data, null, 2) + '\n';
if (mode === '--write') writeFileSync(output, serialized);
else assert(readFileSync(output, 'utf8').replaceAll('\r\n', '\n') === serialized, 'missions.json differs');
console.log('Verified %d catalog files, %d missions, %d releases and %d proposed slots.',
  count, missions.length, missions.flatMap(m => m.releases).length, proposed_slots.length);
