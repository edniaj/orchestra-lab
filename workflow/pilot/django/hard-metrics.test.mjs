import assert from 'node:assert/strict';
import test from 'node:test';
import {hardMetrics} from './hard-metrics.mjs';
import {readJson} from './source.mjs';

const rows=hardMetrics();
const row=(condition,role)=>rows.find(r=>r.condition===condition&&r.role===role);

test('Only the two joint blocks contribute one row each per method',()=>{
  assert.equal(rows.length,10);
  for(const [condition,id] of [['default','django-2'],['early','django-5']]){
    for(const role of ['codex','ours','ryan','pstack','dex']){
      const r=row(condition,role);
      assert.equal(r.id,id);
      assert.equal(r.teamOutput,r.mainOutput+r.helperOutput);
      assert.equal(r.leadMs,r.leadEndMs-r.leadFirstMs);
      assert.equal(r.targetCount,4);
      assert.equal(r.leadTargetLines,4);
    }
  }
});

test('Solo turns exclude waiting for the first launch and any scout work',()=>{
  for(const r of rows.filter(r=>['codex','ryan'].includes(r.role))){
    assert.equal(r.helperOutput,0);
    assert.equal(r.overlapLines,0);
    assert.equal(r.teamSpanMs,r.leadMs);
    assert.equal(r.workerMs,r.leadMs);
  }
  const r=row('early','ryan');
  assert.equal(r.leadFirstMs,187643);
  assert.equal(r.leadMs,239191-187643);
  assert.equal(r.mainOutput,799);
});

test('Both consumers count scout work in full and concurrent time once in the span',()=>{
  const v1=row('default','ours'),pstack=row('default','pstack');
  for(const r of [v1,pstack]){
    assert.equal(r.helperOutput,656+840);
    assert.equal(r.workerMs,23667+(30889-1)+r.leadMs);
    assert.equal(r.teamSpanMs,30889+r.leadMs);
  }
  assert.equal(v1.peakPct,100*18708/258400);
  assert.equal(v1.mainOutput,583);
  assert.equal(v1.overlapLines,355);
  assert.equal(pstack.overlapLines,269);
  assert.equal(row('early','pstack').leadCompactions,0);
  assert.equal(row('early','pstack').compactions,2);
});

test('Dex includes the writer and preserves internal scheduling gaps only in the span',()=>{
  const dex=row('default','dex');
  assert.equal(dex.leadMs,127950-101827);
  assert.equal(dex.teamSpanMs,127950);
  assert.equal(dex.workerMs,23667+30888+(101825-78852)+dex.leadMs);
  assert.equal(dex.helperOutput,656+840+664);
  assert.equal(dex.teamOutput,2707);
  assert.equal(row('early','dex').leadCompactions,2);
  assert.equal(row('early','dex').compactions,5);
});

test('Reject incomplete or inconsistent evidence using in-memory copies',()=>{
  const inputs={records:readJson('records'),usage:readJson('usage'),grades:readJson('grades')};
  const reject=edit=>{
    const data=structuredClone(inputs);
    edit(data);
    assert.throws(()=>hardMetrics(data),assert.AssertionError);
  };
  reject(d=>d.grades.results.pop());
  reject(d=>d.usage.rows.find(r=>r.task==='joint').teamOutput++);
  reject(d=>d.usage.rows.find(r=>r.task==='joint').leadTargetLines=5);
  reject(d=>d.records.runs[2].events.find(t=>t.role==='east').to=-1);
  reject(d=>d.records.runs[5].events.find(t=>t.role==='dex').from=1);
  reject(d=>d.records.runs[2].events.find(t=>t.role==='west').role='east');
});
