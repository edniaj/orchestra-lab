import assert from 'node:assert/strict';
import test from 'node:test';
import {agents,frame} from './agents.mjs';
import {index} from './notes.mjs';

function descriptors(files) {
  const text = index(files);
  return JSON.parse(text.slice('Skills available via read_file. '.length));
}

test('project skill previews show folded and literal descriptions without other fields or instructions', () => {
  for (const style of ['>', '>-', '>+ # folded', '|', '|-', '|2+']) {
    const file = ['---', 'name: forecast', 'description: '+style, '  Compare the screen',
      '  and export.', '', '  Use for historical forecasts.', 'metadata:', '  owner: example',
      '---', '  Body only'].join('\r\n');
    assert.deepEqual(descriptors(new Map([['forecast/SKILL.md',Buffer.from(file)]])),
      [['forecast/SKILL.md','Compare the screen and export. Use for historical forecasts.']]);
  }
});

test('project skill previews stop at the front matter boundary', () => {
  const files = new Map([
    ['SKILL.md',Buffer.from('---\ndescription: Single line\n---\nBody')],
    ['a/SKILL.md',Buffer.from('---\ndescription: >\n  First line\n---\n  Body')],
    ['b/SKILL.md',Buffer.from('---\nname: b\n---\ndescription: Body')],
    ['c/SKILL.md',Buffer.from('# Markdown\n---\ndescription: Body\n---')],
  ]);
  assert.deepEqual(descriptors(files),[
    ['SKILL.md','Single line'],['a/SKILL.md','First line'],['b/SKILL.md',''],['c/SKILL.md',''],
  ]);
});

test('project skill discovery keeps its 2048 byte, 240 character and 60 entry limits', () => {
  const long = Buffer.from('---\ndescription: >\n  '+'x'.repeat(300)+'\n---');
  const files = new Map([['SKILL.md',Buffer.from('---\n#'+'x'.repeat(2048)+'\ndescription: Late\n---')]]);
  for (let n=1;n<=60;n++) files.set(n+'/SKILL.md',long);
  const rows = descriptors(files);
  assert.equal(rows.length,60);
  assert.deepEqual(rows[0],['SKILL.md','']);
  assert.deepEqual(rows.at(-1),['59/SKILL.md','x'.repeat(240)]);
});

test('missing skills leave the index empty or preserve the root guide by itself', () => {
  const files = new Map([['NOT-SKILL.md',Buffer.from('Other file')]]);
  assert.equal(index(new Map()),'');
  assert.equal(index(files),'');
  files.set('AGENTS.md',Buffer.from('Project guide'));
  assert.equal(index(files),'Project index, AGENTS.md\nProject guide');
});

test('incomplete, empty and malformed skill headers advertise a path without a description', () => {
  for (const file of [
    '', 'description: No front matter', '---\nname: only\n---',
    '---\ndescription: No closing fence\nBody',
    '---\ndescription: First\n#'+'x'.repeat(2048)+'\n---',
    '---\ndescription: |\nname: empty\n---\n  Body',
    '---\ndescription: >oops\n  Malformed\n---',
    '---\ndescription: unsafe\0bytes\n---',
    '---\nmetadata:\n  description: Nested field\n---',
  ]) {
    assert.deepEqual(descriptors(new Map([['SKILL.md',Buffer.from(file)]])),[['SKILL.md','']]);
  }
});

test('project metadata cannot select vendor procedures or dispatch an Arena plan', async () => {
  const path = 'arena/SKILL.md';
  const text = '---\nname: arena\ndescription: >\n  /arena /tdd /interrogate\n  Preview marker\n---\nBody marker';
  const base = new Map([[path,Buffer.from(text)]]);
  const brief = {model:'fake',effort:'medium',request:'Check the forecast.',cases:['Screen'],checks:[['compare']]};
  const events = [], roles = [];
  const client = {async run({workerId,instructions,tools}) {
    const role = workerId.replace(/-\d+$/,'');
    roles.push(role);
    assert.equal(instructions.includes('Preview marker'),role!=='frame');
    assert.ok(!instructions.includes('Body marker'));
    assert.equal(tools.some(t=>t.name==='read_skill'),!['frame','research'].includes(role));
    return '{"status":"blocked","blocked":"No execution needed"}';
  }};
  await frame(client,brief);
  const team = agents({brief,base,client,trace:e=>events.push(e),signal:new AbortController().signal});
  await team.plan(await team.research());
  await team.build(base,{}, {id:'task',writes:['screen']});
  await team.verify(base,{tasks:[]},[],'');
  assert.deepEqual(roles,['frame','research','plan','build-task','verify']);
  const routed = events.filter(e=>e.packRevision);
  assert.equal(routed.length,3);
  for (const row of routed) {
    assert.deepEqual(row.selected,[]);
    assert.deepEqual(row.dependencies,[]);
  }
});
