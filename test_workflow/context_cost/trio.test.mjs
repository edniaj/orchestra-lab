import test from 'node:test';
import assert from 'node:assert/strict';
import {copyFileSync,mkdirSync,mkdtempDisposableSync,readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {tmpdir} from 'node:os';
import {report,writeReport} from './trio.mjs';

const read=(dir,name)=>readFileSync(join(dir,name),'utf8');
function workspace(t){
  const temp=mkdtempDisposableSync(join(tmpdir(),'trio-test-'));
  t.after(()=>temp.remove());
  return temp.path;
}
function change(dir,name,edit){
  const record=JSON.parse(read(dir,name));
  edit(record);
  writeFileSync(join(dir,name),JSON.stringify(record));
}
// Replay the archived attempt in scratch space with a different start time.
function fixture(root,id,files=['assignment.json','result.json','state.json','grade.json','events.jsonl']){
  const slot=id+'-orchestra', source=join(import.meta.dirname,'../full_stack/results',slot), dir=join(root,slot);
  mkdirSync(dir);
  for(const name of files){
    copyFileSync(join(source,name),join(dir,name));
    if(name==='assignment.json'||name==='result.json')
      change(dir,name,r=>{r.started='2026-12-25T02:00:00.000Z'});
  }
  return dir;
}
const reruns=data=>data.scorecard.filter(r=>r.arm==='orchestra_rerun');

test('empty rerun shows three pending attempts, excludes earlier stock, and preserves native totals',t=>{
  const root=workspace(t), data=writeReport(root);
  assert.deepEqual(reruns(data).map(r=>[r.mission,r.outcome,r.one_shot_pass]),
    [['F04','pending',null],['F01','pending',null],['F03','pending',null]]);
  assert.deepEqual(data.by_arm.map(r=>[r.graded,r.credited_faults,r.team_tokens,r.estimated_standard_credits]),
    [[3,23,5926078,115.48],[3,36,4649086,null],[3,44,8083465,255.83],[0,null,null,null]]);
  assert.equal(data.deltas.at(-1).team_tokens_delta,null);
  assert.deepEqual(data.deltas.filter(r=>r.baseline==='pstack'&&r.arm==='orchestra_original')
    .map(r=>r.team_tokens_delta),[1344918,1135122,954339,3434379]);
  assert.equal(data.faults.length,49);
  assert.ok(data.faults.every(h=>h.orchestra_rerun===null));
  for(const [name,rows] of Object.entries(data)){
    const csv=read(root,name+'.csv');
    assert.equal(csv.trimEnd().split('\n').length,rows.length+1);
    assert.doesNotMatch(csv,/undefined|NaN|null/);
  }
});

test('independent count from archived events and grades exactly reproduces the three original scores',t=>{
  const root=workspace(t);
  for(const id of ['F04','F01','F03'])fixture(root,id);
  const data=writeReport(root);
  for(const next of reruns(data)){
    const old=data.scorecard.find(r=>r.mission===next.mission&&r.arm==='orchestra_original');
    assert.deepEqual({...next,arm:old.arm},old);
  }
  const [,,old,next]=data.by_arm;
  assert.deepEqual({...next,arm:old.arm},old);
  assert.equal(data.deltas.at(-1).team_tokens_delta_pct,0);
  assert.ok(data.faults.every(h=>h.orchestra_rerun===+h.orchestra_original));
});

test('partial grades, missing telemetry and infrastructure stay separate from performance failures',t=>{
  const root=workspace(t);
  fixture(root,'F04',['assignment.json']);
  const dir=fixture(root,'F01',['assignment.json','result.json','state.json']);
  const failed=fixture(root,'F03',['assignment.json','result.json']);
  change(failed,'result.json',r=>Object.assign(r,{status:'error',submitted:false,cause:'infrastructure'}));
  let data=report(root);
  assert.deepEqual(reruns(data).map(r=>r.outcome),['started','awaiting grade','infrastructure']);
  assert.equal(data.by_arm.at(-1).unresolved,3);
  copyFileSync(join(import.meta.dirname,'../full_stack/results/F01-orchestra/grade.json'),join(dir,'grade.json'));
  data=report(root);
  assert.equal(reruns(data)[1].one_shot_pass,true);
  assert.match(reruns(data)[1].warnings,/Incomplete telemetry/);
  assert.equal(data.by_arm.at(-1).team_tokens,null);
  assert.equal(data.by_arm.at(-1).credited_faults,null);
  assert.equal(data.deltas.at(-1).pass_delta,null);
});

test('diagnostic grade on unsubmitted edits earns neither pass nor fault credit',t=>{
  const root=workspace(t), dir=fixture(root,'F03');
  change(dir,'result.json',r=>Object.assign(r,{status:'blocked',submitted:false,cause:'task'}));
  change(dir,'grade.json',g=>Object.assign(g,{submitted:false,one_shot_pass:false}));
  const data=report(root), row=reruns(data).at(-1);
  assert.deepEqual([row.outcome,row.one_shot_pass,row.faults_detected,row.credited_faults,row.verified_ms],
    ['failed',false,15,0,null]);
  assert.equal(data.by_arm.at(-1).failed,1);
  assert.ok(data.faults.filter(h=>h.mission==='F03').every(h=>h.orchestra_rerun===0));
});

test('a claimed slot, interrupted attempt or missing delivery state stays unresolved',t=>{
  const root=workspace(t);
  fixture(root,'F04',[]);
  const dir=fixture(root,'F01',['assignment.json']);
  writeFileSync(join(dir,'events.jsonl'),'{"kind":"failure"}\n{"ms":');
  fixture(root,'F03',['assignment.json','result.json','grade.json']);
  const data=report(root);
  assert.deepEqual(reruns(data).map(r=>r.outcome),['claimed','interrupted','incomplete']);
  assert.equal(data.by_arm.at(-1).unresolved,3);
  assert.equal(data.by_arm.at(-1).usage_complete,false);
});

test('unreconciled event counters suppress token comparisons without erasing grades',t=>{
  const root=workspace(t), dir=fixture(root,'F04');
  for(const id of ['F01','F03'])fixture(root,id);
  writeFileSync(join(dir,'events.jsonl'),read(dir,'events.jsonl').replace(/"cumulative_input_tokens":\d+/,
    '"cumulative_input_tokens":0'));
  const data=report(root), total=data.by_arm.at(-1);
  assert.match(reruns(data)[0].warnings,/Inconsistent input delta/);
  assert.deepEqual([total.graded,total.passes,total.credited_faults,total.team_tokens,total.estimated_standard_credits],
    [3,3,44,null,null]);
  assert.equal(data.deltas.at(-1).team_tokens_delta_pct,null);
});

test('rejects reused attempts and mismatched assignment, result, test submission or grade',t=>{
  for(const [file,edit,reason] of [
    ['assignment.json',a=>{a.started='2026-12-24T15:08:12.047Z'},/reused attempt/],
    ['assignment.json',a=>{a.prompt+=' changed'},/assignment/],
    ['assignment.json',a=>{a.revision='other'},/assignment/],
    ['result.json',r=>{r.request_sha256='other'},/result request_sha256/],
    ['result.json',r=>{r.changes.find(c=>c.path.startsWith('exchange/test_')).after+='\n'},/graded tests/],
    ['grade.json',g=>{g.regression_v2.fingerprint='other'},/fixture/],
  ]){
    const root=workspace(t);
    change(fixture(root,'F01'),file,edit);
    assert.throws(()=>report(root),reason);
  }
});
