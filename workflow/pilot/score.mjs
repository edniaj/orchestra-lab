// Offline replay. Neither the stored classifications nor the stored pass counts
// enter the score. Candidate expressions go through the restricted parser only.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {approaches} from './stress.mjs';
import {parse} from './jobs/parse.mjs';
import {grade} from './jobs/grade.mjs';

const solo=['direct','ryan'],parallel=['ours','pstack','dex'],roles=[...solo,...parallel];
const fields={
  notes:'exists valid seen snapshot',
  tracker:'published imported cutoff withdrawn previous',
  delivery:'build ran receipt matched day target'
};
const prompts=await approaches();
const instructions=Object.fromEntries(roles.map(k=>[k,createHash('sha256').update(prompts[k]).digest('hex')]));
const models=new Set();
const sum=(rows,key)=>rows.reduce((n,row)=>n+row[key],0);
const sameMembers=(a,b)=>assert.deepEqual([...a].sort(),[...b].sort());
const read=(row,file)=>row.reads.some(r=>r.file===file&&r.valid===true);
const count=n=>Number.isSafeInteger(n)&&n>=0;

function load(path,type,helpers){
  const {runs}=JSON.parse(readFileSync(new URL(path,import.meta.url),'utf8'));
  assert.equal(runs.length,3,path);
  assert.equal(new Set(runs.map(r=>r.id)).size,3,'Repeated run ID');
  return runs.map(({id,exit,events})=>{
    assert(id!=null&&count(exit),'Missing run metadata');
    const [fixture,...turns]=events;
    assert.equal(fixture.type,type);
    assert.deepEqual(fixture.instructions,instructions,'Method instructions changed in '+id);
    sameMembers(new Set(turns.map(t=>t.role)),[...roles,...helpers]);
    for(const t of turns){
      assert.equal(t.type,'turn');
      assert(typeof t.model==='string'&&t.model.length);
      models.add(t.model);
      assert(count(t.events)&&Array.isArray(t.reads)&&t.reads.every(r=>typeof r.valid==='boolean'));
      assert(t.usage.some(u=>u.input>0)&&t.usage.every(u=>count(u.input)&&count(u.output)),'Missing usage in '+id);
    }
    return {id,fixture,turns,helpers:turns.filter(t=>helpers.includes(t.role))};
  });
}

function auditStages(turns,area){
  const prefix='audit-'+area+'-';
  const rows=turns.filter(t=>t.stage.startsWith(prefix));
  assert(rows.length===1||rows.length===2,'Missing or extra audit of '+area);
  assert(rows.at(-1).valid===true&&read(rows.at(-1),area+'.csv'),'Unresolved audit of '+area);
  return rows.map((_,i)=>prefix+(i+1));
}

function exact(row,truth){
  assert(Array.isArray(row.answers)&&row.answers.length===8,'Missing decisions for '+row.role+' '+row.stage);
  return row.answers.filter((pair,i)=>{
    assert(Array.isArray(pair)&&pair.length===2&&pair.every(v=>typeof v==='string'));
    return pair[0]===truth[i].action&&pair[1]===truth[i].proof;
  }).length;
}

const areas=['east','west'];
const cohorts=load('comparison.json','case',areas);
assert.equal(new Set(cohorts.map(c=>c.fixture.next)).size,3,'Repeated release');
for(const {fixture:f,helpers} of cohorts){
  sameMembers(f.soloOrder,solo);
  sameMembers(f.parallelOrder,parallel);
  assert.equal(f.trigger,3650);
  assert.match(f.next,/^release-[a-f0-9]{8}\.csv$/);
  sameMembers(f.slices.map(s=>s[0]),areas);
  for(const [area,rev,issue] of f.slices){
    assert.match(rev,/^[a-f0-9]{64}$/);
    assert.match(issue,/^T\d{4}$/);
    const rows=helpers.filter(t=>t.role===area);
    assert.deepEqual(rows.map(t=>t.stage),auditStages(rows,area));
  }
  assert.equal(f.selected.length,8);
  assert.equal(f.revised.length,8);
  assert.equal(new Set([...f.slices.map(s=>s[2]),...f.selected.map(r=>r.id)]).size,10);
  sameMembers(f.state,['stable','stable','stable','flipped','flipped','flipped','withdrawn','withdrawn']);
  f.selected.forEach((before,i)=>{
    const after=f.revised[i];
    assert.match(before.id,/^T\d{4}$/);
    assert.equal(after.id,before.id);
    assert.match(before.action,/^[CR]$/);
    assert.match(before.proof,/^[a-f0-9]{8}$/);
    if(f.state[i]==='stable')assert.deepEqual(after,before);
    if(f.state[i]==='withdrawn')assert.deepEqual([after.action,after.proof],['?','?']);
    if(f.state[i]==='flipped'){
      assert.equal(after.action,before.action==='C'?'R':'C');
      assert.match(after.proof,/^[a-f0-9]{8}$/);
    }
  });
}

const jobs=load('jobs/results.json','job',['feature.md','regression.md']);
sameMembers(jobs.map(j=>j.fixture.job),Object.keys(fields));
for(const {fixture,turns,helpers} of jobs){
  sameMembers(fixture.order,roles);
  assert.equal(turns.length,7);
  assert(turns.every(t=>t.job===fixture.job));
  assert(helpers.every(t=>read(t,t.role)),'Missing job helper read');
}
assert.equal(models.size,1,'Different models in the saved trials');

function summarize(runs,role,score){
  const peaks=[],leads=[],workers=[],scores=[];
  for(const {fixture,turns,helpers} of runs){
    const lead=turns.filter(t=>t.role===role);
    leads.push(...lead);
    if(parallel.includes(role))workers.push(...helpers);
    peaks.push(Math.max(...lead.flatMap(t=>t.usage.map(u=>u.input))));
    scores.push(score(fixture,lead));
  }
  const totals=Object.fromEntries(Object.keys(scores[0]).map(k=>[k,sum(scores,k)]));
  const all=[...leads,...workers],usage=all.flatMap(t=>t.usage);
  return {...totals,medianPeakLeadInput:peaks.sort((a,b)=>a-b)[1],
    input:sum(usage,'input'),output:sum(usage,'output'),helperInput:sum(workers.flatMap(t=>t.usage),'input'),
    compactions:sum(all,'events'),helperCompactions:sum(workers,'events'),
    auditRetries:all.filter(t=>t.stage?.endsWith('-2')).length};
}

function migration(f,lead){
  const initial=solo.includes(lead[0].role)?['start',...areas.flatMap(a=>auditStages(lead,a))]:[];
  assert.deepEqual(lead.map(t=>t.stage),[...initial,'aggregate','batch','shift','check']);
  const [aggregate,batch,shift,check]=lead.slice(-4);
  assert(Array.isArray(aggregate.issues)&&aggregate.issues.length===2&&new Set(aggregate.issues).size===2,
    'Expected exactly two distinct audit findings');
  const unsigned=f.slices.filter(s=>aggregate.issues.includes(s[2])).length;
  const first=exact(batch,f.selected),second=exact(shift,f.revised);
  const proof=(row,path)=>Number(read(row,'active.txt')&&read(row,path));
  return {primary:unsigned+first+second,unsigned,batch:first,shift:second,
    matchingReads:proof(batch,'current.csv')+proof(shift,f.next),
    check:exact(check,f.revised),checkReads:proof(check,f.next)};
}

function patch({job},[lead]){
  const {passed,total}=grade(job,parse(lead.expression,fields[job].split(' ')));
  assert.equal(total,{notes:16,tracker:200,delivery:96}[job]);
  return {firstPass:Number(passed===total),cases:passed};
}

if(process.argv.includes('--baseline-rows')){
  for(const {id,fixture,turns,helpers} of [...cohorts,...jobs])for(const role of roles){
    const lead=turns.filter(t=>t.role===role);
    const crew=parallel.includes(role)?[...lead,...helpers]:lead;
    const isJob=fixture.type==='job';
    const score=isJob?patch(fixture,lead).firstPass:migration(fixture,lead).primary;
    const inputs=rs=>rs.flatMap(t=>t.usage.map(u=>u.input));
    console.log(JSON.stringify({study:isJob?'rules':'stress',id,condition:'3650',
      role:role==='direct'?'codex':role,score,possible:isJob?1:18,model:lead[0].model,window:lead[0].usage[0].window,
      leadPeak:Math.max(...inputs(lead)),leadInput:sum(lead.flatMap(t=>t.usage),'input'),
      teamInput:sum(crew.flatMap(t=>t.usage),'input'),leadCompactions:sum(lead,'events'),compactions:sum(crew,'events')}));
  }
}else{
  const methods=Object.fromEntries(roles.map(role=>[role,{
    comparison:summarize(cohorts,role,migration),jobs:summarize(jobs,role,patch)
  }]));
  console.log(JSON.stringify({model:[...models][0],possible:{
    primary:54,unsigned:6,batch:24,shift:24,matchingReads:6,check:24,checkReads:3,firstPass:3,cases:312
  },methods},null,2));
}
