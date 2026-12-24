import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import test from 'node:test';
import {lengths,report} from './cost_gap.mjs';
import {documentReads} from './record_reads.mjs';

test('input sizes reconcile independently across interleaved sessions, including signed differences',()=>{
  const event=(worker,input,cached)=>({worker,input,cached,kind:'usage'});
  const es=[event('x',100,10),event('y',200,0),event('x',120,110),event('y',210,197)];
  const s=lengths(es);
  assert.deepEqual(s,{opening:290,growth:30,residual:-7,following:2,near:1});
  assert.equal(s.opening+s.growth+s.residual,es.reduce((n,r)=>n+r.input-r.cached,0));
  for(const kind of ['compaction','meter-issue'])assert.throws(()=>lengths([...es,{kind}]),/Continuity/);
});

test('team deltas reconcile to the matched activity and category exports',()=>{
  const {grouped,totals,activity}=report();
  assert.equal(grouped.orchestra.near,1780);
  assert.equal(grouped.orchestra.following,1842);
  assert.deepEqual(totals.map(r=>r.extra),[738405,3972160,85270]);
  for(const [file,rows] of Object.entries({cost_gap:totals,activity_gap:activity})){
    assert.equal(readFileSync(new URL(file+'.csv',import.meta.url),'utf8'),
      [Object.keys(rows[0]),...rows.map(Object.values)].map(r=>r.join(',')).join('\n')+'\n');
  }
});
test('matches numbered records from the six frozen repositories to logged character lengths',async()=>{
  const rows=await documentReads();
  const counts=Object.groupBy(rows,r=>r.arm+' '+r.visit);
  assert.deepEqual(Object.fromEntries(Object.entries(counts).map(([k,v])=>[k,v.length])),
    {'codex first':72,'orchestra first':72,'orchestra another_worker':354,'orchestra same_worker':1});
  assert.equal(readFileSync(new URL('record_reads.csv',import.meta.url),'utf8'),
    [Object.keys(rows[0]),...rows.map(Object.values)].map(r=>r.map(v=>JSON.stringify(v)).join(',')).join('\n')+'\n');
});
