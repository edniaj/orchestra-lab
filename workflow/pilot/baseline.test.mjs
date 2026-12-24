import test from 'node:test';
import assert from 'node:assert/strict';
import {compare,groupComparisons,labels} from './baseline.mjs';

function block(id,condition='default'){
  return Object.keys(labels).map(role=>({role,id,condition,task:'ticket',study:'repair',
    model:'test',window:1000,score:1,possible:1,leadPeak:50,leadInput:200,teamInput:200,
    compactions:0,leadCompactions:0}));
}
test('Pairs on ID, includes failures, charges all helper input, and uses Codex even if shuffled',()=>{
  const a=block('a'),b=block('b');
  Object.assign(a.find(r=>r.role==='ours'),{score:0,leadPeak:30,leadInput:100,teamInput:400});
  const r=compare([...b,...a].reverse()).find(t=>t.role==='ours');
  assert.deepEqual([r.score,r.possible,r.scoreDelta],[1,2,-1]);
  assert.deepEqual([r.windowUsed,r.windowUsedPctChange,r.mainPctChange],[40,-20,-25]);
  assert.deepEqual([r.helpers,r.helperDelta,r.totalDelta,r.totalPctChange],[300,300,200,50]);
});
test('Never compares a missing baseline, duplicate method or a different ticket',()=>{
  assert.throws(()=>compare(block('a').slice(1)),/Missing codex/);
  assert.throws(()=>compare([...block('a'),block('a')[1]]),/Duplicate/);
  const a=block('a');a[1].task='another';
  assert.throws(()=>compare(a),/Mismatched task/);
});
test('Keeps compression settings and models separate',()=>{
  const a=block('a'),b=block('b','early');
  assert.throws(()=>compare([...a,...b]),/Mismatched condition/);
  assert.equal(groupComparisons([...a,...b]).length,10);
  a[1].model='other';
  assert.throws(()=>compare(a),/Mismatched model/);
});
