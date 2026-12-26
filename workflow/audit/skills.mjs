// Offline inventory and routing check. Run from any directory with Node 24.
import assert from 'node:assert/strict';
import {existsSync, readFileSync} from 'node:fs';
import {posix} from 'node:path';
import {agents, frame} from '../../orchestra/agents.mjs';
import {catalog, readPack, selection, skillCall} from '../../orchestra/skills.mjs';
import lock from '../../vendor/pstack.lock.json' with {type: 'json'};
import {buildResearchPrompt} from '../research.mjs';
import {delivery, owner} from '../../orchestra/contract.mjs';

const report = readFileSync(new URL('skills.md', import.meta.url), 'utf8');
const paths = Object.keys(lock.files);
const entries = catalog();
const books = paths.filter(p => p.startsWith('skills/poteto-mode/playbooks/'));
const profiles = paths.filter(p => p.startsWith('agents/'));
const scripts = paths.filter(p => p.includes('/scripts/'));
assert.equal(lock.revision, '200f83121db39557df1aaed3bd11738d6b4f2eff');
assert.equal(JSON.parse(readPack('.cursor-plugin/plugin.json')).version, '0.15.51');
assert.deepEqual([paths.length, entries.length, books.length, profiles.length, scripts.length],
  [643, 63, 22, 2, 513]);
const rows = [...report.matchAll(/^\| \[([a-z0-9-]+)\]\(\.\.\/\.\.\/vendor\/pstack\/([^)]+\.md)\)/gm)];
assert.deepEqual(rows.map(([, name, path]) => name+' '+path).sort(), [
  ...entries.map(s => s.name+' '+s.path),
  ...books.map(p => posix.basename(p, '.md')+' '+p),
].sort(), 'Inventory must cover each procedure and playbook once');
for (const [, href] of report.matchAll(/\]\((\.\.?\/[^#\s)]+)/g))
  assert.ok(existsSync(new URL(href, import.meta.url)), href);

// readPack checks the Git blob before accepting or rejecting the file type.
let text = 0, images = 0, links = 0;
for (const path of paths) {
  if (/\.(png|jpg)$/.test(path)) {
    assert.throws(() => skillCall('read_skill', {path}), /Expected a text reference/, path);
    images++;
    continue;
  }
  const source = readPack(path);
  let body = '';
  for (;;) {
    const page = skillCall('read_skill', {path, start: body.length});
    const next = /\n\[Continue at start=(\d+)\]$/.exec(page);
    if (!next) { body += page; break; }
    assert.ok(next.index > 0, path);
    body += page.slice(0, next.index);
    assert.equal(Number(next[1]), body.length, path);
  }
  assert.equal(body, source, path);
  text++;
  if (!path.endsWith('.md')) continue;
  // Relative inline links only. URL reachability and section anchors are separate.
  for (const [, href] of source.matchAll(/\]\(([^\s)]+)\)/g)) {
    const target = href.split('#')[0];
    if (!target || /^\w+:/.test(target)) continue;
    const resolved = posix.join(posix.dirname(path), target).replace(/\/$/, '');
    assert.ok(Object.hasOwn(lock.files, resolved) || paths.some(p => p.startsWith(resolved+'/')),
      path+' -> '+target);
    links++;
  }
}
assert.deepEqual([text, images, links], [636, 7, 329]);

// Count selections separately from file reads. Only one adapter has extra roles.
const stages = ['plan', 'build', 'verify'];
const guidance = [];
for (const {name, mode, path} of entries) {
  const request = '/'+name+' example';
  if (path.startsWith('automations/')) {
    assert.equal(mode, 'reference-only');
    assert.throws(() => selection({request}), /reference-only/);
    for (const stage of stages)
      assert.throws(() => selection({skills:{[stage]:[name]}}), /reference-only/);
    continue;
  }
  const expected = {plan:[], build:[], verify:[]};
  expected[name==='tdd' ? 'build' : name==='interrogate' ? 'verify' : 'plan'].push(name);
  assert.deepEqual(selection({request}), expected);
  if (name==='arena') {
    assert.equal(mode, 'arena-planning');
    continue;
  }
  assert.equal(mode, 'guidance');
  guidance.push(name);
}
assert.equal(guidance.length, 59);
const brief = {model:'fake',effort:'medium',request:'Change a word.', cases:['The word changes.'], checks:[['example']]};
const base = new Map([['word.txt', Buffer.from('old')]]);
const task = {id:'word', goal:'Change the word.', writes:['word.txt'], checks:[0], cases:[0], after:[]};
const plan = {tasks:[task], options:[], contract:'Replace old.', assumption:'Plain text.'};
const signal = new AbortController().signal;
const team = (skills, run) => agents({brief:{...brief,skills}, base, client:{run}, signal, trace:()=>{}});
const seen = [];
async function inspect({workerId, prompt, tools, call}) {
  const names = tools.map(t => t.name);
  seen.push(workerId);
  assert.ok(!names.includes('list_skills') && !names.includes('read_skill'));
  if (workerId==='frame') assert.deepEqual(names, []);
  else if (workerId.startsWith('research-')) {
    assert.equal(prompt, buildResearchPrompt(owner(brief), delivery(brief)));
    await call('assign_helpers', {jobs:[{assignment:'Inspect the word.'}]});
  } else assert.deepEqual(names.sort(), ['list_files','read_file','search_repo']);
  return 'A word.';
}
await frame({run:inspect}, brief);
await team({plan:['architect']}, inspect).research();
assert.deepEqual(seen.map(id => id.replace(/-\d+$/, '')), ['frame','research','researcher']);

// A project without its own skills and without a selection still gets the pinned library.
await team({}, async ({instructions, call}) => {
  const path = 'skills/architect/SKILL.md';
  assert.ok(!instructions.includes(readPack(path)));
  assert.ok((await call('list_skills', {query:'architect'})).includes(path));
  assert.equal(await call('read_skill', {path}), readPack(path));
  return JSON.stringify(plan);
}).plan('A word.');

// Check the actual dispatched prompts, including a second planning selection.
const candidate = {...plan, rationale:'Use the existing file.'};
const drafts = ['arena-candidate-1','arena-candidate-2'];
const replies = {
  'arena-frame':{rubric:['Word changed', 'File kept', 'Checks assigned']},
  [drafts[0]]:candidate, [drafts[1]]:candidate,
  'arena-pick':{...plan, arena:{base:'candidate-1', why:'Same file.', grafts:[],
    scores:{'candidate-1':[2,2,2], 'candidate-2':[2,2,2]}, rejected:'None.', convergence:'Same plan.'}},
  'arena-verify':{status:'pass', evidence:'word.txt is assigned.'},
};
const leaves = {
  'principle-separate-before-serializing-shared-state':drafts,
  'principle-laziness-protocol':['arena-pick'],
  'principle-redesign-from-first-principles':['arena-pick'],
  'principle-prove-it-works':['arena-verify'],
  architect:Object.keys(replies),
};
const arenaRoles = [];
const result = await team({plan:['arena','architect']}, async ({workerId, instructions, tools}) => {
  const role = workerId.replace(/-\d+$/, '');
  arenaRoles.push(role);
  assert.deepEqual(tools.map(t => t.name).sort(),
    ['list_files','list_skills','read_file','read_skill','search_repo']);
  for (const [name, expected] of Object.entries(leaves)) {
    const source = readPack('skills/'+name+'/SKILL.md');
    assert.equal(instructions.includes(source), expected.includes(role), role+' '+name);
  }
  return JSON.stringify(replies[role]);
}).plan('A word.');
assert.deepEqual(arenaRoles, Object.keys(replies));
assert.match(result.arena.crossJudge, /skipped/i);

// Each ordinary skill, alone, in each supported stage. No actual check or edit.
let sessions = 0;
for (const name of guidance) {
  const {path} = entries.find(e => e.name===name);
  const source = readPack(path);
  for (const stage of stages) {
    const roles = team({[stage]:[name]}, async ({instructions, tools, call}) => {
      sessions++;
      assert.ok(instructions.includes(source), stage+' '+name);
      const names = tools.map(t => t.name);
      assert.ok(names.includes('list_skills') && names.includes('read_skill'));
      assert.ok(!names.includes('assign_helpers'));
      assert.ok((await call('list_skills', {folder:posix.dirname(path)+'/'})).includes(path));
      assert.ok((await call('read_skill', {path})).startsWith(source.slice(0,128)));
      return '{"status":"blocked","summary":"Offline probe."}';
    });
    if (stage==='plan') await roles.plan('A word.');
    if (stage==='build') await roles.build(base, plan, task, assert.fail);
    if (stage==='verify') await roles.verify(base, plan, [], '', assert.fail);
  }
}
assert.equal(sessions, 177);
console.log(JSON.stringify({revision:lock.revision, files:paths.length, text, images, links,
  guidance:guidance.length, adapter:'arena-planning', referenceOnly:entries.filter(e => e.mode==='reference-only').length,
  playbooks:books.length, profiles:profiles.length, scriptTreeFiles:scripts.length,
  mockGuidanceSessions:sessions, mockArenaSessions:arenaRoles.length}, null, 2));
