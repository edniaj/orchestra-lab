// Read-only fixtures. Never dispatch a participant or run a grader.
import assert from 'node:assert/strict';
import {existsSync,readFileSync} from 'node:fs';
import test from 'node:test';
import {actionFor,preflight,usage} from './campaign.mjs';

test('only the three approved slots, singly or concurrently and no retries',()=>{
  for(const args of [[],['--other'],['--live'],['--live','F01','F03'],['--check','F01'],['--live','F06']])
    assert.throws(()=>actionFor(args,()=>false),/exactly one/);
  const ids=actionFor(['--check']).ids;
  assert.deepEqual(ids,['F04','F01','F03']);
  assert.deepEqual(actionFor(['--live-selected'],()=>false).ids,ids);
  assert.throws(()=>actionFor(['--live-selected'],dir=>dir.endsWith('F01-orchestra')),/claimed/);
  for(const id of ids){
    assert.deepEqual(actionFor(['--live',id],()=>false).ids,[id]);
    assert.throws(()=>actionFor(['--live',id],()=>true),/claimed/);
    for(const action of ['--compare','--grade'])assert.throws(()=>actionFor([action,id],()=>false),/No F/);
  }
});

test('stock trigger and six baselines reconcile against raw records in separate slots',()=>{
  const expected={F04:[[1788144,9,17,true],[3017971,13,17,true]],
    F01:[[1658157,10,16,true],[2292095,16,16,true]],F03:[[2479777,4,16,false],[2773399,15,16,true]]};
  for(const [id,scores] of Object.entries(expected)){
    const archived=existsSync(new URL('./rerun/'+id+'-orchestra/versions.json',import.meta.url));
    const {out,rows,meta,base,versions}=preflight(id,archived);
    assert.ok(out.replaceAll('\\','/').endsWith('/context_cost/rerun/'+id+'-orchestra'));
    assert.deepEqual([meta.id,meta.arm,base.size,versions.effort,versions.compaction],
      [id,'orchestra',5797,'medium','default']);
    assert.deepEqual(rows.map(r=>[r.total,r.faults_caught,r.faults_possible,r.pass]),scores);
  }
});

test('trace-only events preserve usage and cannot conceal a broken meter or reused session',()=>{
  const events=readFileSync(new URL('F01-orchestra/events.jsonl',import.meta.url),'utf8')
    .trim().split(/\r?\n/).map(JSON.parse);
  const model=events.find(e=>e.kind==='usage').model, sessions=new Set();
  events.unshift({kind:'read_batch'}, {kind:'compaction'});
  const t=usage(events,model,sessions);
  assert.deepEqual([t.read_batches,t.compactions,t.passages,t.usage_records,t.total],[1,1,5,248,2051062]);
  assert.throws(()=>usage(events,model,sessions),/reuse/);
  assert.throws(()=>usage([...events,{kind:'meter-issue'}],model),/Incomplete usage/);
  events.find(e=>e.kind==='usage').input++;
  assert.throws(()=>usage(events,model),/Inconsistent/);
});
