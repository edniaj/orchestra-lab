// Offline reconstruction of source access, scopes and reported context for each team.
import {readFileSync,writeFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {view,sha,readJson} from './source.mjs';
import {scenario,plan} from './run.mjs';

const read=f=>readFileSync(new URL(f,import.meta.url));
const corpus=process.argv[2];
const livePartial=process.argv.includes('--partial');
const roles=['codex','ryan','ours','pstack','dex'];
const sum=a=>a.reduce((v,n)=>v+n,0);
const record=livePartial?null:readJson('records');
const models=new Set(),windows=new Set(),rows=[];
if(record)assert.equal(record.runs.length,plan.length);

function locations(content,r){
  if(!content)return [];
  const hits=[];
  for(const row of content.split('\n')){
    if(r.tool==='search_repo'){
      const hit=row.match(/^([^:]+):(\d+) /);
      if(hit)hits.push(hit[1]+':'+hit[2]);
    }else if(r.tool==='read_file'){
      const hit=row.match(/^(\d+) /);
      if(hit)hits.push(r.args.path.replaceAll('\\','/').replace(/^\.\//,'')+':'+hit[1]);
    }
  }
  return hits;
}
function examine(agent,files){
  const u=agent.usage;
  assert(u.length&&u.every(t=>Number.isSafeInteger(t.input)&&t.input>=0&&Number.isSafeInteger(t.output)&&t.output>=0&&t.window>0));
  assert(agent.events>=0&&Number.isSafeInteger(agent.events));
  assert(agent.to>=agent.from);
  u.forEach(t=>windows.add(t.window));models.add(agent.model);
  const lines=[];
  let empty=0;
  for(const [j,r] of agent.reads.entries()){
    const text=j<24?view(files,r.tool,r.args):null;
    assert.equal(text!==null,r.valid);
    assert.equal(text?.length||0,r.chars);
    if(['No matches.','No lines at that range.'].includes(text))empty++;
    lines.push(...locations(text,r));
  }
  return {role:agent.role,peak:Math.max(...u.map(t=>t.input)),input:sum(u.map(t=>t.input)),
    output:sum(u.map(t=>t.output)),compactions:agent.events,lines,reads:agent.reads.length,
    empty,unavailable:agent.reads.filter(r=>!r.valid).length,usedNote:agent.reads.some(r=>r.valid&&r.args.path==='progress.md')};
}
for(let i=0;i<plan.length;i++){
  let raw;
  try{raw=read('block-'+i+'.jsonl').toString().trim().split(/\r?\n/).map(JSON.parse)}
  catch(e){if(livePartial&&e.code==='ENOENT')continue;throw e}
  const [header,f,...other]=raw;
  if(!f&&livePartial)continue;
  const tail=other.at(-1)?.type==='exit'?other.pop():{exit:1,interrupted:true};
  assert.equal(header.protocol,sha(read('protocol.md')));
  if(record)assert.deepEqual(record.runs[i],{...header,...tail,events:[f,...other]});
  const {fixture,files,issue,output,methods}=await scenario(corpus,i);
  assert.deepEqual(f,fixture);
  const names=f.task==='joint'?['forms','orm']:[f.task];
  const targets=names.flatMap(n=>readJson(n).edits.map(e=>e.file+':'+e.line));
  const turns=other.filter(r=>r.type==='turn');
  const by=Object.fromEntries(turns.map(r=>[r.role,r]));
  assert.equal(Object.keys(by).length,turns.length);
  if(!tail.exit&&other.at(-1)?.type==='end'){
    assert.equal(other.at(-1).threads,8);
    assert.deepEqual(Object.keys(by).sort(),[...roles,'writer','east','west'].sort());
  }
  const metrics={};
  for(const t of turns){
    assert(t.prompt.includes(issue));
    if(roles.includes(t.role))assert(t.prompt.endsWith(output));
    if(methods[t.role])assert(t.prompt.includes(methods[t.role]));
    if(['writer','ours','pstack'].includes(t.role))for(const scout of ['east','west']){
      if(by[scout])assert(t.prompt.includes(by[scout].reply)&&t.from>=by[scout].to);
    }
    if(t.role==='dex')assert(!by.writer||t.from>=by.writer.to);
    const snapshot=t.role==='dex'?new Map(files).set('progress.md',by.writer?.reply||''):files;
    metrics[t.role]=examine(t,snapshot);
  }
  for(const role of roles){
    const lead=metrics[role];
    if(!lead){if(!livePartial)rows.push({id:header.id,task:f.task,condition:f.condition,role,missing:true});continue}
    const scouts=['ours','pstack','dex'].includes(role)?[metrics.east,metrics.west]:[];
    const workers=[...scouts,role==='dex'?metrics.writer:null,lead].filter(Boolean);
    const lines=workers.flatMap(r=>r.lines);
    const shared=new Set(scouts.flatMap(r=>r?.lines||[]));
    const touched=new Set(lines);
    const uniqueLead=new Set(lead.lines);
    const n=k=>sum(workers.map(r=>r[k]));
    rows.push({id:header.id,task:f.task,condition:f.condition,role,
      leadPeak:lead.peak,workerPeak:Math.max(...workers.map(r=>r.peak)),
      leadInput:lead.input,teamInput:n('input'),teamOutput:n('output'),
      leadCompactions:lead.compactions,compactions:n('compactions'),
      toolCalls:n('reads'),unavailable:n('unavailable'),empty:n('empty'),usedNote:lead.usedNote,
      atLimit:workers.filter(r=>r.reads>=24).map(r=>r.role),
      degraded:workers.length!==({codex:1,ryan:1,ours:3,pstack:3,dex:4})[role],
      workers:workers.map(({role,reads,peak,input,output,compactions})=>({role,reads,peak,input,output,compactions})),
      targetCount:targets.length,teamTargetLines:targets.filter(v=>touched.has(v)).length,
      leadTargetLines:targets.filter(v=>uniqueLead.has(v)).length,
      distinctSourceLines:touched.size,sourceLineAppearances:lines.length,
      leadLinesAlsoReadByScouts:[...uniqueLead].filter(v=>shared.has(v)).length});
  }
}
assert(models.size<=1&&windows.size<=1);
if(!livePartial){
  assert.equal(rows.length,30);
  const audit={model:[...models][0],window:[...windows][0],recordsSha256:sha(read('records.json')),rows};
  writeFileSync(new URL('usage.json',import.meta.url),JSON.stringify(audit,null,2)+'\n');
}
for(const r of rows)console.log(r.id,r.role,r.leadPeak,r.teamInput,r.leadCompactions,r.compactions,r.teamTargetLines,r.targetCount);
