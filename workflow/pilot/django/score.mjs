// Offline report. Preserve per-task values, including failures. Avoid treating unit tests as task repetitions.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {readJson,sha,pin} from './source.mjs';
import {plan} from './run.mjs';
import {groupComparisons,table} from '../baseline.mjs';
const bytes=file=>readFileSync(new URL(file,import.meta.url));
const hash=file=>sha(bytes(file));
const g=readJson('grades'),u=readJson('usage'),d=readJson('records');
assert.equal(g.pin,pin);
assert.equal(g.recordSha256,hash('records.json'));
assert.equal(u.recordsSha256,g.recordSha256);
assert.equal(g.acceptanceSha256,hash('acceptance.py'));
assert.equal(g.graderSha256,hash('grade.py'));
if(g.approvalsSha256)assert.equal(g.approvalsSha256,hash('approved.json'));
assert.equal(g.results.length,30);
assert.equal(u.rows.length,30);
assert.equal(d.runs.length,plan.length);
const methods=['codex','ryan','ours','pstack','dex'];
const sum=(rs,k)=>rs.reduce((n,r)=>n+r[k],0);
const med=(rs,k)=>{const a=rs.map(r=>r[k]).sort((a,b)=>a-b);return a[Math.floor(a.length/2)]};
const rows=[];
for(const [i,[task,condition]] of plan.entries()){
  const id='django-'+i,run=d.runs[i];
  assert.deepEqual([run.id,run.task,run.condition],[id,task,condition]);
  assert.equal(run.protocol,hash('protocol.md'));
  const ctrl=g.controls[task];
  assert(ctrl.clean.native.ok&&ctrl.clean.acceptance.ok&&!ctrl.broken.native.ok&&!ctrl.broken.acceptance.ok);
  assert.equal(ctrl.clean.native.tests,ctrl.broken.native.tests);
  for(const role of methods){
    const match=r=>r.id===id&&r.role===role&&r.task===task&&r.condition===condition;
    const grade=g.results.find(match),usage=u.rows.find(match);
    assert(grade&&usage);
    const {native:n,acceptance:a}=grade;
    const {workers,...metrics}=usage;
    assert(!metrics.missing,'Missing delivery. Do not impute missing telemetry.');
    assert.equal(grade.correct,!!(run.exit===0&&n?.ok&&a?.ok&&n.tests===ctrl.clean.native.tests&&n.skipped===ctrl.clean.native.skipped&&a.total===ctrl.clean.acceptance.total));
    if(grade.status==='exact')assert.equal(grade.hash,ctrl.clean.hash);
    assert.equal(sum(workers,'input'),metrics.teamInput);
    assert.equal(sum(workers,'compactions'),metrics.compactions);
    rows.push({...metrics,atLimit:metrics.atLimit.join('|'),status:grade.status,exact:grade.exact,
      correct:Number(grade.correct),window:u.window,leadPercent:+(100*metrics.leadPeak/u.window).toFixed(2),
      nativeRun:n?n.tests-n.skipped:null,skips:n?.skipped,failures:n?n.failures+n.errors:null,
      acceptancePassed:a?.passed,acceptanceTotal:a?.total,patchHash:grade.hash});
  }
}
const keys=Object.keys(rows[0]);
const cell=x=>JSON.stringify(x??'');
const csv=keys.join(',')+'\n'+rows.map(r=>keys.map(k=>cell(r[k])).join(',')).join('\n')+'\n';
writeFileSync(new URL('outcomes.csv',import.meta.url),csv);
const summary=[];
for(const condition of ['default','early'])for(const role of methods){
  const rs=rows.filter(r=>r.condition===condition&&r.role===role);
  assert.equal(rs.length,3);
  const row={condition,role,correct:sum(rs,'correct'),exact:sum(rs,'exact'),medianLead:med(rs,'leadPeak'),
    medianWorker:med(rs,'workerPeak'),teamInput:sum(rs,'teamInput'),teamOutput:sum(rs,'teamOutput'),
    leadCompactions:sum(rs,'leadCompactions'),allCompactions:sum(rs,'compactions'),calls:sum(rs,'toolCalls'),
    found:sum(rs,'teamTargetLines'),openedByLead:sum(rs,'leadTargetLines'),atLimit:rs.filter(r=>r.atLimit).length};
  summary.push(row);
}
const attempts=rows.map(r=>({study:'django',condition:r.condition,id:r.id,task:r.task,model:u.model,
  role:r.role,score:r.correct,possible:1,window:r.window,leadPeak:r.leadPeak,leadInput:r.leadInput,
  teamInput:r.teamInput,leadCompactions:r.leadCompactions,compactions:r.compactions}));
const againstCodex=groupComparisons(attempts);
if(process.argv.includes('--baseline-rows')){
  for(const r of attempts)console.log(JSON.stringify(r));
}else{
  console.table(summary);
  for(const condition of ['default','early']){
    console.log('Direct Codex baseline · '+condition+' compaction');
    console.log(table(againstCodex.filter(r=>r.condition===condition)));
  }
  console.log('Incomplete teams',rows.filter(r=>r.degraded).length,'Unchecked alternatives',g.review.length);
  console.log('Total physical worker compactions',sum(d.runs.flatMap(r=>r.events.filter(e=>e.type==='turn')),'events'));
}
writeFileSync(new URL('scores.json',import.meta.url),JSON.stringify({model:u.model,window:u.window,
  inputs:Object.fromEntries(['records.json','usage.json','grades.json','outcomes.csv','protocol.md'].map(k=>[k,hash(k)])),summary,againstCodex},null,2)+'\n');
