// Offline supplement for the joint ticket. Offsets are relative to the block's
// worker clock. These partial traces include scheduling gaps and shared scouts.
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {pin,readJson,sha} from './source.mjs';

const methods=['codex','ours','ryan','pstack','dex'];
const scouts=['east','west'];
const sum=(items,key)=>items.reduce((n,item)=>n+item[key],0);
const count=n=>Number.isSafeInteger(n)&&n>=0;

function evidence(){
  const {inputs}=readJson('scores');
  function load(name){
    const file=name+'.json';
    const bytes=readFileSync(new URL(file,import.meta.url));
    assert.equal(sha(bytes),inputs[file],'Changed '+file);
    return JSON.parse(bytes);
  }
  const records=load('records'),usage=load('usage'),grades=load('grades');
  assert.equal(usage.recordsSha256,inputs['records.json']);
  assert.equal(grades.recordSha256,inputs['records.json']);
  return {records,usage,grades};
}

function turnsByRole(run,usage){
  const [trial,...turns]=run.events;
  const end=turns.pop();
  assert.equal(run.exit,0);
  assert.deepEqual([trial.type,trial.task,trial.condition,trial.pin,'django-'+trial.block],
    ['trial','joint',run.condition,pin,run.id]);
  assert.equal(trial.trigger,run.condition==='early'?18500:null);
  assert(end.type==='end'&&end.threads===turns.length&&count(end.duration));
  const roles=[...methods,...scouts,'writer'];
  assert.deepEqual(turns.map(t=>t.role).sort(),roles.sort(),'Missing or duplicate turn in '+run.id);
  const byRole=Object.fromEntries(turns.map(t=>[t.role,t]));
  for(const t of turns){
    assert(t.type==='turn'&&t.model===usage.model&&t.usage.length);
    assert(count(t.from)&&count(t.to)&&t.from<=t.to&&t.to<=end.duration,'Invalid timing for '+t.role);
    assert(t.usage.every(u=>count(u.input)&&count(u.output)&&u.window===usage.window));
    assert(count(t.events)&&t.events===t.usage.at(-1).completedCompactions);
  }
  for(const role of ['ours','pstack','writer']){
    assert(scouts.every(s=>byRole[s].to<=byRole[role].from),'Scout still active at '+role+' start');
  }
  assert(byRole.writer.to<=byRole.dex.from,'Writer still active at Dex start');
  return byRole;
}

export function hardMetrics({records,usage,grades}=evidence()){
  const joint=r=>r.task==='joint';
  const runs=records.runs.filter(joint),audit=usage.rows.filter(joint),results=grades.results.filter(joint);
  assert.equal(grades.pin,pin);
  assert(count(usage.window)&&usage.window>0);
  assert.equal(runs.length,2);
  assert.equal(audit.length,2*methods.length);
  assert.equal(results.length,audit.length);
  return ['default','early'].flatMap(condition=>{
    const run=runs.find(r=>r.condition===condition);
    assert(run,'Missing '+condition+' block');
    const {id}=run,turns=turnsByRole(run,usage);
    return methods.map(role=>{
      const match=r=>r.id===id&&r.condition===condition&&r.role===role;
      const row=audit.find(match),grade=results.find(match);
      assert(row&&grade&&!row.missing&&!row.degraded,'Missing evidence for '+id+' '+role);
      const {leadTargetLines,targetCount,leadLinesAlsoReadByScouts:overlapLines,compactions,leadCompactions}=row;
      assert.equal(grade.exit,run.exit);
      assert.equal(grade.total,4);
      assert.equal(targetCount,grade.total);
      assert(count(leadTargetLines)&&leadTargetLines<=targetCount);
      assert(count(overlapLines)&&overlapLines<=row.distinctSourceLines);

      const lead=turns[role];
      const helpers=['ours','pstack','dex'].includes(role)?scouts.map(s=>turns[s]):[];
      if(role==='dex')helpers.push(turns.writer);
      const team=[...helpers,lead];
      assert.deepEqual(row.workers,team.map(t=>({
        role:t.role,reads:t.reads.length,peak:Math.max(...t.usage.map(u=>u.input)),
        input:sum(t.usage,'input'),output:sum(t.usage,'output'),compactions:t.events
      })));
      assert.equal(row.leadPeak,Math.max(...lead.usage.map(u=>u.input)));
      assert.equal(row.leadInput,sum(lead.usage,'input'));
      assert.equal(row.teamInput,sum(row.workers,'input'));
      assert.equal(leadCompactions,lead.events);
      assert.equal(compactions,sum(team,'events'));
      const mainOutput=sum(lead.usage,'output');
      const helperOutput=sum(helpers.flatMap(t=>t.usage),'output');
      const teamOutput=mainOutput+helperOutput;
      assert.equal(teamOutput,row.teamOutput);

      // A span counts simultaneous work once and preserves internal gaps.
      const teamSpanMs=Math.max(...team.map(t=>t.to))-Math.min(...team.map(t=>t.from));
      const workerMs=team.reduce((n,t)=>n+(t.to-t.from),0);
      return {id,condition,role,mainOutput,helperOutput,teamOutput,
        leadFirstMs:lead.from,leadEndMs:lead.to,leadMs:lead.to-lead.from,teamSpanMs,workerMs,
        peakPct:100*row.leadPeak/usage.window,leadTargetLines,targetCount,overlapLines,compactions,leadCompactions};
    });
  });
}
