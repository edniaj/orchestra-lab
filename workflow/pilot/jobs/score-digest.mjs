// Offline replay of the paired-builder trial. No model calls or generated code execution.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {digestMethods, request, revision, paths} from './digest.mjs';
import {gradeDigest} from './digest-grade.mjs';

const load=path=>JSON.parse(readFileSync(new URL(path,import.meta.url),'utf8')).runs;
const initial=load('digest-results.json'),parallel=load('scout-results.json');
assert.equal(initial.length,1);
assert.equal(parallel.length,1);
assert.equal(initial[0].events[0].scouts,undefined);
assert.equal(parallel[0].events[0].scouts,2);
const methods=await digestMethods();
const sha=s=>createHash('sha256').update(s).digest('hex');
const sum=values=>values.reduce((a,b)=>a+b,0);
const models=new Set();
const keyFiles=['tests/chart.txt','tests/mail.txt','ops/backfill.md','ops/receipt.md'];
for(const {id,events} of [...initial,...parallel]){
  const [fixture,...all]=events;
  assert.equal(fixture.type,'digest');
  assert.equal(fixture.revision,revision);
  assert.equal(fixture.request,request);
  const arms=Object.keys(methods).filter(k=>!fixture.scouts||!['direct','ryan'].includes(k));
  assert.deepEqual(fixture.methods,Object.fromEntries(arms.map(k=>[k,sha(methods[k])])));
  assert.deepEqual([...fixture.order].sort(),arms.sort());
  const end=all.pop();
  assert.equal(end.type,'end');
  assert(all.every(t=>arms.includes(t.role)));
  let threads=0;
  for(const role of fixture.order){
    const team=all.filter(t=>t.role===role);
    const outcome=team.pop();
    const rows=team.filter(t=>t.type==='turn');
    assert.equal(rows.length,team.length);
    const helpers=rows.filter(t=>t.stage.startsWith('scout'));
    const lead=rows.filter(t=>['lead','scope'].includes(t.stage));
    const research=[...lead,...helpers];
    const builders=rows.filter(t=>['send','select'].includes(t.stage));
    const covered=turns=>keyFiles.filter(file=>turns.some(t=>t.reads.some(r=>r.valid&&r.file===file)));
    for(const r of rows){
      models.add(r.model);
      assert(r.usage.length>0&&r.usage.every(u=>u.input>=0&&u.output>=0&&u.window>0));
      assert(r.reads.every(f=>!f.valid||paths.includes(f.file)));
      assert(typeof r.output==='string'&&r.from<=r.to);
    }
    const result={id,role,scouts:helpers.length,
      model:rows[0]?.model,window:rows[0]?.usage[0]?.window,leadCompactions:sum(lead.map(r=>r.events)),
      leadInput:sum(lead.flatMap(r=>r.usage.map(u=>u.input))),
      leadPeak:Math.max(...lead.flatMap(r=>r.usage.map(u=>u.input))),
      teamInput:sum(rows.flatMap(r=>r.usage.map(u=>u.input))),
      teamOutput:sum(rows.flatMap(r=>r.usage.map(u=>u.output))),
      compactions:sum(rows.map(r=>r.events)),researchReads:covered(research),
      builderReads:covered(builders)};
    if(outcome.type==='stopped'){
      console.log(JSON.stringify({...result,whole:false,reason:outcome.reason}));
      continue;
    }
    assert.equal(outcome.type,'graded');
    const solo=['direct','ryan'].includes(role);
    assert.deepEqual(lead.map(r=>r.stage),solo?['lead']:['scope','lead']);
    const questions=solo?[]:JSON.parse(lead[0].output);
    assert(Array.isArray(questions)&&questions.length<=2);
    if(fixture.scouts){
      assert.equal(questions.length,2);
      assert.equal(new Set(questions).size,2);
      assert(questions.every(q=>typeof q==='string'&&q.trim()));
      assert(helpers.length===2&&helpers.every(r=>r.reads.some(x=>x.valid)));
      result.scoutOverlapMs=Math.min(...helpers.map(r=>r.to))-Math.max(...helpers.map(r=>r.from));
      assert(result.scoutOverlapMs>0);
    }
    assert.deepEqual(helpers.map(r=>r.stage).sort(),questions.map((_,i)=>'scout'+i));
    assert(helpers.every(r=>r.from>=lead[0].to&&r.to<=lead.at(-1).from));
    assert.deepEqual(builders.map(r=>r.stage).sort(),['select','send']);
    assert(builders.every(r=>r.from>=lead.at(-1).to));
    const overlap=Math.min(...builders.map(r=>r.to))-Math.max(...builders.map(r=>r.from));
    assert(overlap>0);
    const scores=gradeDigest(Object.fromEntries(builders.map(r=>[r.stage,r.output])));
    assert.deepEqual(outcome,{type:'graded',role,...scores});
    threads+=3+helpers.length;
    console.log(JSON.stringify({...result,...scores,whole:scores.passed===scores.total,builderOverlapMs:overlap}));
  }
  if(all.every(t=>t.type!=='stopped'))assert.equal(end.threads,threads);
}
assert.equal(models.size,1);
