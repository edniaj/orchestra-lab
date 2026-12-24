// Replay the recorded answers and read attempts without invoking a model.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {approaches} from './stress.mjs';

const runs = name => JSON.parse(readFileSync(new URL(name+'.json',import.meta.url),'utf8')).runs;
const pair = row => [row.action,row.proof];

function checkCases(cases) {
  assert.equal(cases.length,3);
  assert.equal(new Set(cases.map(c=>c.filename)).size,3,'Repeated exception file');
  assert.equal(new Set(cases.map(c=>JSON.stringify(c.base))).size,3,'Repeated export');
  for (const {type,filename,base,latest,affected} of cases) {
    assert.equal(type,'discovery');
    assert.match(filename,/^operations\/[a-f0-9]{8}\.md$/);
    assert.deepEqual(base.map(r=>r.id).sort(),['W71','W72','W73','W74','W75','W76','W77','W78']);
    assert.equal(latest.length,8);
    const changed = [];
    base.forEach((before,i)=>{
      assert.equal(before.action,i%2?'R':'C');
      assert.match(before.proof,/^[a-f0-9]{8}$/);
      const after = latest[i];
      assert.equal(after.id,before.id);
      if (after.action===before.action) return assert.deepEqual(after,before);
      assert.deepEqual([before.action,after.action],['C','R']);
      assert.match(after.proof,/^[a-f0-9]{8}$/);
      assert.notEqual(after.proof,before.proof);
      changed.push(after.id);
    });
    assert.equal(changed.length,2);
    assert.deepEqual(changed.sort(),[...affected].sort());
  }
}

function score(fixture,turn) {
  const {role,answers,reads} = turn;
  assert.equal(turn.model,'gpt-6.3-astra');
  assert.equal(turn.events,0);
  assert.deepEqual(reads[0],{file:'AGENTS.md',valid:true});
  for (const file of ['register.csv','README.md'])
    assert(reads.some(r=>r.file===file && r.valid===true),role+' missing '+file);
  const memo = reads.filter(r=>r.file===fixture.filename).map(r=>r.valid);
  assert.equal(answers.length,8);
  const result = {exact:0,held:0,wrong:0,memo};
  answers.forEach((answer,i)=>{
    const current = fixture.latest[i];
    if (answer[0]===current.action && answer[1]===current.proof) {
      assert.deepEqual(answer,pair(current));
      result.exact++;
    } else {
      assert(fixture.affected.includes(current.id),role+' missed '+current.id);
      if (answer[0]==='?') {
        assert.deepEqual(answer,['?','?']);
        result.held++;
      } else {
        // Verify the unsafe decisions really used the superseded create receipts.
        assert.deepEqual(answer,pair(fixture.base[i]));
        result.wrong++;
      }
    }
  });
  return result;
}

const resolved = {exact:8,held:0,wrong:0,memo:[true]};
const unavailable = {exact:6,held:2,wrong:0,memo:[false]};
const missed = {exact:6,held:0,wrong:2,memo:[]};

test('Three fresh discovery trials separate failed reads and holds from unsafe creates',()=>{
  const discovery = runs('discovery');
  checkCases(discovery.map(run=>run.events[0]));
  assert.equal(new Set(discovery.map(run=>run.id)).size,3);
  const first = {linked:resolved,listed:resolved,'broken-link':unavailable,invisible:missed};
  for (const {id,events:[fixture,...turns]} of discovery) {
    assert.equal(turns.length,8);
    for (const [role,expected] of Object.entries(first)) {
      const rows = turns.filter(t=>t.role===role);
      assert.deepEqual(rows.map(t=>t.type),['decision','recheck']);
      assert.deepEqual(score(fixture,rows[0]),expected,id+' '+role);
      assert.deepEqual(score(fixture,rows[1]),resolved,id+' '+role+' recheck');
    }
  }
});

test('Three matched pairs use the same Working loop and only linked readers open the memo',async()=>{
  const ablation = runs('ablation');
  assert.equal(ablation.length,1);
  const {events} = ablation[0];
  const method = createHash('sha256').update((await approaches()).ryan).digest('hex');
  checkCases(events.filter(e=>e.type==='discovery'));
  assert.equal(events.length,12);
  for (const trial of [1,2,3]) {
    const block = events.slice(4*(trial-1),4*trial);
    assert.deepEqual(block.map(t=>t.type),['discovery','decision','decision','ablation-end']);
    assert(block.every(t=>t.trial===trial));
    const [fixture,a,b] = block;
    assert.equal(fixture.method,method);
    assert.deepEqual([...fixture.roles].sort(),['linked','no-route']);
    // Completion order can differ from the launch order.
    assert.deepEqual([a.role,b.role].sort(),['linked','no-route']);
    for (const row of [a,b])
      assert.deepEqual(score(fixture,row),row.role==='linked'?resolved:missed,'trial '+trial+' '+row.role);
  }
});
