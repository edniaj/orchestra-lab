import assert from 'node:assert/strict';
import {isUtf8} from 'node:buffer';
import {spawnSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {fileURLToPath} from 'node:url';
import lock from '../vendor/pstack.lock.json' with {type: 'json'};
import {arenaLeaves, catalog, guidance, readPack, selection, skillCall} from './skills.mjs';

test('Benny is available for reference without dispatching an automation', () => {
  const refs = catalog().filter(s=>s.mode==='reference-only');
  assert.equal(refs.length,3);
  for (const {name,path} of refs) {
    assert.throws(()=>selection({request:'/'+name+' now'}), /reference-only/);
    assert.throws(()=>selection({skills:{plan:[name]}}), /reference-only/);
    assert.ok(skillCall('read_skill',{path}).includes(name));
  }
});

test('each Arena phase receives the full pinned leaf skills it needs', () => {
  for (const [role,names] of Object.entries({
    'arena-candidate-1':['separate-before-serializing-shared-state'],
    'arena-pick':['laziness-protocol','redesign-from-first-principles'],
    'arena-verify':['prove-it-works'],
  })) {
    const text=guidance([],arenaLeaves(role));
    for (const name of names) assert.ok(text.includes(readPack('skills/principle-'+name+'/SKILL.md')));
  }
});

const pack = new URL('../vendor/pstack/', import.meta.url);
const cli = fileURLToPath(new URL('../orchestra.mjs', import.meta.url));

test('every vendored file matches its pinned Git blob, including binary assets', () => {
  assert.equal(lock.repository, 'cursor/plugins');
  assert.equal(lock.revision, '200f83121db39557df1aaed3bd11738d6b4f2eff');
  assert.equal(Object.keys(lock.files).length, 643);
  for (const [path, sha] of Object.entries(lock.files)) {
    const bytes = readFileSync(new URL(path, pack));
    const hash = createHash('sha1').update('blob ' + bytes.length + '\0').update(bytes).digest('hex');
    assert.equal(hash, sha, path);
    if (isUtf8(bytes) && !bytes.includes(0)) assert.equal(readPack(path), bytes.toString(), path);
    else assert.throws(() => readPack(path), /text reference/, path);
  }
});

test('catalog covers 60 pstack skills and three Benny procedures with front matter intact', () => {
  const entries = catalog();
  const skills = new Map(entries.map(s => [s.name, s]));
  assert.equal(entries.length, 63);
  assert.equal(skills.size, 63);
  assert.equal(entries.filter(s => s.path.startsWith('skills/')).length, 60);
  assert.equal(entries.filter(s => s.path.startsWith('automations/benny/skills/')).length, 3);
  for (const {path, name, description, manual} of entries) {
    assert.ok(Object.hasOwn(lock.files, path) && path.endsWith('/' + name + '/SKILL.md'), path);
    assert.ok(description.trim(), name);
    assert.equal(manual, name !== 'setup-pstack', name);
  }
  assert.match(skills.get('make-bot-ui').description, /^Use when building .*wake a Grok Bot .*Tailscale\.$/);
  assert.match(skills.get('automate-me').description, /^Use for "automate me"/);
});

test('library reads accept only exact pinned paths', () => {
  for (const path of ['../pstack.lock.json', '../pstack/README.md', 'skills/../README.md', 'README.md#x',
    'skills\\arena\\SKILL.md', 'file:///README.md', '%2e%2e/README.md', 'toString', 'missing.md', null]) {
    assert.throws(() => readPack(path), /Unknown pstack file/, String(path));
  }
});

test('manual requests select skills once per stage and keep Research separate', () => {
  const request = 'Document /arena and /tdd in the README.';
  assert.deepEqual(selection({request}), {plan: [], build: [], verify: []});
  assert.deepEqual(selection({request: '/arena compare designs'}), {plan: ['arena'], build: [], verify: []});
  const skills = {plan: ['architect'], build: ['tdd'], verify: ['interrogate']};
  assert.deepEqual(selection({request, skills}), skills);
  assert.deepEqual(selection({request: '/tdd handle duplicates', skills}), skills);
  assert.deepEqual(selection({request: '/interrogate review changes'}).verify, ['interrogate']);
  for (const bad of [{research: ['architect']}, {build: ['arena']}, {verify: ['unknown']},
    {plan: 'architect'}, {build: ['../README.md']}, ['tdd']]) {
    assert.throws(() => selection({request, skills: bad}), /skill|plan/i, JSON.stringify(bad));
  }
});

test('only selected procedures enter guidance, other references load on demand', () => {
  const tdd = readPack('skills/tdd/SKILL.md');
  assert.ok(!guidance([]).includes(tdd));
  assert.ok(guidance(['tdd']).includes(tdd));
  const folder = 'skills/typescript-best-practices/references/';
  const path = folder + 'patterns.md';
  assert.ok(skillCall('list_skills', {folder}).split('\n').includes(path));
  assert.match(skillCall('list_skills', {query: 'Grok Bot'}), /skills\/make-bot-ui\/SKILL.md \[manual\]/);
  assert.throws(() => skillCall('read_skill', {path, start: -1}), /Invalid/);
  assert.throws(() => skillCall('read_skill', {path, start: readPack(path).length + 1}), /Offset/);
});

test('long skill pages reassemble without gaps or duplication', () => {
  const path = 'skills/statechart/SKILL.md';
  const first = skillCall('read_skill', {path});
  const next = /\n\[Continue at start=(\d+)\]$/.exec(first);
  assert.ok(next && next.index > 0);
  const rest = skillCall('read_skill', {path, start: Number(next[1])});
  assert.equal(first.slice(0, next.index) + rest, readPack(path));
});

test('original discovery lists paths, restrictions and descriptions for every skill',()=>{
  const rows=skillCall('list_skills',{}).split('\n');
  const entries=catalog();
  assert.deepEqual(rows,entries.map(s=>s.path+' '+(s.mode==='reference-only'?'[reference-only] ':s.manual?'[manual] ':'')+s.description.slice(0,128)));
  assert.deepEqual(skillCall('list_skills',{start:4}).split('\n'),rows.slice(4));
  assert.equal(skillCall('list_skills',{start:rows.length}),'');
  assert.match(skillCall('list_skills',{query:'architect'}),/skills\/architect\/SKILL.md /);
  assert.equal(skillCall('list_skills',{query:'no-such-specific-procedure'}),'');
  const name='principle-prove-it-works';
  assert.equal(guidance([name],[name]),guidance([name]));
  assert.match(guidance([]),/Read referenced leaf skills in full/);
});

test('long folder listings continue at a complete entry', () => {
  const folder='skills/statechart/';
  const paths=[];
  for (;;) {
    const page=skillCall('list_skills',{folder,start:paths.length}).split('\n');
    const next=/^\[Continue at start=(\d+)\]$/.exec(page.at(-1));
    if (next) page.pop();
    assert.ok(page.length>0);
    paths.push(...page);
    if (!next) break;
    assert.equal(Number(next[1]),paths.length);
  }
  assert.deepEqual(paths,Object.keys(lock.files).filter(p=>p.startsWith(folder)));
});

test('CLI lists and opens skills without a model, a login or write access', () => {
  function command(...args) {
    const result = spawnSync(process.execPath, ['--permission', '--allow-fs-read=*', cli, 'skills', ...args],
      {cwd: import.meta.dirname, env: {}, encoding: 'utf8', windowsHide: true, timeout: 10000});
    if (result.error) throw result.error;
    return result;
  }
  const inventory = command();
  assert.equal(inventory.status, 0, inventory.stderr);
  assert.deepEqual(JSON.parse(inventory.stdout), catalog());
  const arena = command('arena');
  assert.equal(arena.status, 0, arena.stderr);
  assert.equal(arena.stdout.trimEnd(), readPack('skills/arena/SKILL.md').trimEnd());
  assert.equal(command('/arena').stdout, arena.stdout);
  const missing = command('unknown');
  assert.equal(missing.status, 1);
  assert.match(missing.stderr, /Unknown pstack skill/);
});
