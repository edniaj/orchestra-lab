// Three separate follow-ups. Only --live <id> claims a slot or opens a model transport.
import assert from 'node:assert/strict';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {appendFileSync,existsSync,mkdirSync,readFileSync,readdirSync,renameSync,rmdirSync,writeFileSync} from 'node:fs';
import {mkdtempDisposable} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {dirname,join} from 'node:path';
import {bundle,diff,gradeDelivery,ledger,retain,storeResult} from '../full_stack/study.mjs';
import {checkPublic,grade,loadMission} from '../full_stack/grader.mjs';
import {runCodex} from '../full_stack/codex.mjs';
import {openTransport} from '../runner/transport.mjs';
import {auditEvents} from './cache_audit.mjs';

const here=import.meta.dirname, study=join(here,'../full_stack'), original=join(study,'results');
const arm='orchestra', stock=join(here,'F01-orchestra'), rerun=join(here,'rerun');
// Plain pass and faults, original Orchestra pass and faults.
const baselines={F04:[true,9,true,13],F01:[true,10,true,16],F03:[false,4,true,15]};
const slot=id=>join(rerun,id+'-orchestra');
const sha=file=>createHash('sha256').update(readFileSync(file)).digest('hex');
const read=(dir,name)=>JSON.parse(readFileSync(join(dir,name+'.json'),'utf8'));
const lines=(dir,name)=>readFileSync(join(dir,name+'.jsonl'),'utf8').trim().split(/\r?\n/).filter(Boolean).map(JSON.parse);
const snapshot=(root,name)=>join(root,'snapshot',name.slice(6)+'.txt');
function put(out,name,data) {
  const path=join(out,name+'.json');
  writeFileSync(path+'.tmp',JSON.stringify(data,null,2),{flush:true});
  renameSync(path+'.tmp',path);
}

// Both previous iterations are immutable. Archive the exact bytes used this time,
// including a possible new module under orchestra/context and this controller.
function sources(out,archived) {
  const protocol=sha(join(original,'protocol.json'));
  assert.equal(protocol,'8b16d83f76879457b67167062b98836ec95edf0591076f42a3e0cee9adede100');
  assert.equal(sha(join(stock,'versions.json')),'ab6225e0cb0e30914f18c0c578f0bd53105ba243758a9e570cbe2896f5050fb8');
  const prior=read(stock,'versions'), {hashes,packages,arms,effort,compaction}=read(original,'protocol');
  assert.equal(prior.protocol,protocol);
  assert.equal(prior.launcher,sha(join(here,'stock.mjs')));
  for(const p of packages)for(const a of arms)
    assert.ok(existsSync(join(original,p.id+'-'+a,'grade.json')),'Original study unfinished');
  for(const [name,hash] of Object.entries(hashes)){
    const old=prior.changes[name];
    assert.equal(sha(old?snapshot(study,name):join(study,name)),hash,name);
    if(old){
      assert.equal(old.original,hash);
      assert.equal(sha(snapshot(here,name)),old.current,name);
    }
  }
  const modules=folder=>readdirSync(folder).filter(n=>n.endsWith('.mjs')&&!n.endsWith('.test.mjs'));
  const extra=join(study,'../../orchestra/context');
  if(!archived)for(const name of modules(dirname(extra)))
    assert.ok(Object.hasOwn(hashes,'../../orchestra/'+name),'Unexpected module '+name);
  const names=archived?Object.keys(read(out,'versions').changes):[
    ...Object.keys(prior.changes),...(!existsSync(extra)?[]:modules(extra).map(n=>'../../orchestra/context/'+n))];
  for(const name of Object.keys(prior.changes))assert.ok(names.includes(name));
  assert.ok(names.length<=3);
  const changes={};
  for(const name of names){
    if(!Object.hasOwn(prior.changes,name))assert.match(name,/^\.\.\/\.\.\/orchestra\/context\/[\w-]+\.mjs$/);
    changes[name]={original:hashes[name]??null,stock:prior.changes[name]?.current??null,
      current:sha(archived?snapshot(out,name):join(study,name))};
  }
  const versions={protocol,changes,launcher:sha(import.meta.filename),audit:sha(join(here,'cache_audit.mjs')),
    model:prior.model,effort,compaction};
  for(const id of Object.keys(baselines)){
    const dir=slot(id);
    if(existsSync(join(dir,'versions.json')))assert.deepEqual(read(dir,'versions'),versions,'Different iteration in '+id);
  }
  if(archived){
    assert.equal(sha(join(out,'snapshot/campaign.mjs.txt')),versions.launcher);
  }
  return {versions,packages};
}

// The same worker/session checks as the original cache audit. Keep every usage
// and meter event. Routing evidence is recorded separately from model requests.
export function usage(events,model,sessions) {
  const trace=events.filter(e=>!['handoff','read_batch','compaction','cleanup-failed'].includes(e.kind));
  assert.ok(!trace.some(e=>e.kind==='meter-issue'),'Incomplete usage');
  const {workers,totals:t}=auditEvents(trace,model,sessions);
  assert.equal(t.calls,events.filter(e=>e.kind==='usage').length);
  const roles=[...workers.values()], main=roles.filter(w=>['lead','research','plan','verify'].includes(w.role));
  const peak=list=>Math.max(...list.map(w=>w.peak_input));
  const count=role=>roles.filter(w=>w.role.split('-')[0]===role).length;
  const lists=events.filter(e=>e.tool==='list_skills'&&!e.failed);
  const handoffs=events.filter(e=>e.kind==='handoff');
  return {sessions:t.workers,research_helpers:count('researcher'),builders:count('build'),
    repairs:count('fix'),reviewers:count('verify'),usage_records:t.calls,
    lookups:lists.length,lookup_chars:lists.reduce((n,e)=>n+e.chars,0),
    skill_reads:events.filter(e=>e.tool==='read_skill').length,
    handoffs:handoffs.length,passages:handoffs.filter(e=>e.status==='included').length,
    read_batches:events.filter(e=>e.kind==='read_batch').length,reads:t.reads,
    shared_paths:t.multi_worker_paths,distinct_paths:t.distinct_paths,
    compactions:events.filter(e=>e.kind==='compaction').length,main_peak:peak(main),max_peak:peak(roles),
    lead_input:t.lead_input,helper_input:t.helper_input,input:t.team_input,cached:t.cached_input,
    uncached:t.uncached_input,output:t.team_output,total:t.team_tokens,
    estimated_standard_credits:+((200*t.uncached_input+10*t.cached_input+1000*t.team_output)/1e6).toFixed(2)};
}

function resultFor(dir,meta) {
  const {started,...assignment}=read(dir,'assignment'), result=read(dir,'result');
  assert.deepEqual(assignment,meta);
  assert.equal(result.started,started);
  for(const [key,value] of Object.entries(meta))
    if(key!=='prompt'||dir===slot(meta.id)||dir===stock)assert.deepEqual(result[key],value,key);
  assert.notEqual(result.cause,'infrastructure','Infrastructure failure. Preserve the attempt without a grade.');
  return result;
}

function measure(dir,version,meta,sessions) {
  const result=resultFor(dir,meta), g=read(dir,'grade'), events=lines(dir,'events');
  assert.equal(events[0].revision,meta.revision);
  assert.equal(g.regression_v2.mission,meta.id);
  assert.equal(g.submitted,result.submitted);
  assert.equal(g.one_shot_pass,g.public.passed&&g.private.passed&&g.regression_detects&&result.submitted);
  assert.equal(g.faults_total,meta.id==='F04'?17:16);
  assert.equal(g.faults_detected,Object.values(g.regression_v2.detected_by_fault).filter(t=>t.length).length);
  if(result.submitted&&meta.arm===arm){
    const state=read(dir,'state');
    assert.equal(state.phase,'delivered');
    assert.equal(state.review.status,'pass');
    assert.ok(state.results.length&&state.results.every(r=>r.code===0&&r.revision===state.revision));
  }
  return {version,...usage(events,meta.model,sessions),
    check_invocations:existsSync(join(dir,'checks.jsonl'))?lines(dir,'checks').length:0,
    public_count:g.public.checks.length,private_count:g.private.checks.length,
    seconds_to_submit:Math.round(result.elapsed_ms/1000),
    seconds_to_verified:g.one_shot_pass?Math.round((result.elapsed_ms+g.verification_ms)/1000):null,
    faults_caught:g.faults_detected,faults_possible:g.faults_total,pass:g.one_shot_pass};
}

export function preflight(id,archived=false) {
  assert.ok(Object.hasOwn(baselines,id),'Unapproved slot');
  const out=slot(id), {versions,packages}=sources(out,archived), sessions=new Set();
  const stockDir=join(original,'F01-orchestra'),{started,...brief}=read(stockDir,'assignment');
  const p=packages.find(p=>p.id==='F01');
  assert.deepEqual([brief.id,brief.arm,brief.model,brief.limits],['F01',arm,p.model,p.limits]);
  assert.equal(brief.revision,p.revision);
  assert.equal(createHash('sha256').update(brief.prompt).digest('hex'),p.request);
  assert.equal(brief.request_sha256,p.request);
  assert.notEqual(read(stock,'assignment').started,started);
  const first=measure(stockDir,'original',brief,sessions), next=measure(stock,'candidate',brief,sessions);
  for(const row of [first,next])assert.deepEqual([row.pass,row.faults_caught,row.faults_possible],[true,16,16]);
  assert.deepEqual([first.estimated_standard_credits,next.estimated_standard_credits],[76.69,66.15]);
  assert.ok(next.total<first.total);
  const mission=loadMission(id), {files:base,prompt,revision,request_sha256}=bundle(mission);
  const {model,limits,title}=mission, meta={id,arm,title,model,revision,request_sha256,limits,prompt};
  assert.equal(model,versions.model);
  assert.deepEqual({id,revision,request:request_sha256,files:base.size,participant:mission.participant_sha256,model,limits},
    packages.find(p=>p.id===id));
  const plain=measure(join(original,id+'-codex'),'codex',{...meta,arm:'codex'},sessions);
  if(id==='F01')assert.deepEqual(meta,brief);
  const old=id==='F01'?first:measure(join(original,id+'-orchestra'),'original',meta,sessions);
  assert.deepEqual([plain.pass,plain.faults_caught,old.pass,old.faults_caught],baselines[id]);
  return {out,mission,base,meta,versions,sessions,rows:[plain,old]};
}

// Adapted from the frozen stock.mjs. One waiting research lead and three seats.
function limit(client,signal,seats) {
  const waiting=[];
  return {async run(job){
    if(job.workerId.startsWith('research-'))return client.run(job);
    if(seats)seats--;
    else await new Promise(resolve=>waiting.push(resolve));
    try{signal.throwIfAborted();return await client.run(job)}
    finally{if(waiting.length)waiting.shift()();else seats++}
  }};
}

async function run({out,mission,base,meta,versions}) {
  assert.ok(Object.values(versions.changes).some(v=>v.current!==v.stock),'No changes since stock');
  assert.equal(execFileSync('codex',['--version'],{windowsHide:true,encoding:'utf8'}).trim(),mission.cli);
  mkdirSync(rerun,{recursive:true});
  mkdirSync(out); // Exclusive even after interruption. No resume or retry.
  for(const name of Object.keys(versions.changes)){
    const path=snapshot(out,name);
    mkdirSync(dirname(path),{recursive:true});
    writeFileSync(path,readFileSync(join(study,name)),{flag:'wx'});
  }
  writeFileSync(join(out,'snapshot/campaign.mjs.txt'),readFileSync(import.meta.filename),{flag:'wx'});
  put(out,'versions',versions);
  sources(out,true);
  const {limits,model,prompt}=meta, start=Date.now(), ctl=new AbortController(),signal=ctl.signal;
  const assignment={...meta,started:new Date(start).toISOString()};
  put(out,'assignment',assignment);
  const meter=ledger(limits,ctl), log=(name,r)=>appendFileSync(join(out,name+'.jsonl'),JSON.stringify(r)+'\n');
  const event=r=>{log('events',{ms:Date.now()-start,...r});meter(r)};
  const record={event,save:state=>put(out,'state',state),check:r=>log('checks',r)};
  const checks=async files=>{
    try{return await checkPublic(mission,4,diff(base,files))}
    catch(error){ctl.abort(Error('Public grader unavailable'));throw error}
  };
  const timer=setTimeout(()=>ctl.abort(Error('Time budget exhausted')),limits.wall_ms);
  try{
    const {files,...result}=await retain(async done=>{
      await using tmp=await mkdtempDisposable(join(tmpdir(),'orchestra-cost-'));
      // The pinned transport accepts an existing ChatGPT login only and strips API keys.
      const client=await openTransport({cwd:tmp.path,model,effort:versions.effort,trigger:null,signal,codex:'codex',
        onUsage:(worker,u)=>event({kind:'usage',worker,input:u.input_tokens,cached:u.cached_input_tokens,
          output:u.output_tokens,window:u.window_tokens,model,...u}),
        onMeterIssue:(worker,reason)=>event({kind:'meter-issue',worker,reason}),
        onIsolation:(worker,data)=>event({kind:'isolation',worker,...data}),
        onCompaction:worker=>event({kind:'compaction',worker})});
      try{
        const value=await runCodex({arm,files:base,prompt,model,signal,checks,record,
          client:limit(client,signal,limits.concurrent_helpers)});
        signal.throwIfAborted();clearTimeout(timer);done(value);
      }finally{await client.close()}
    },event);
    storeResult(out,{...assignment,elapsed_ms:Date.now()-start,...result,changes:diff(base,files)});
  }catch(error){
    event({kind:'failure',message:String(signal.reason?.message??error.message).slice(0,300)});
    throw error;
  }finally{clearTimeout(timer)}
}

async function gradeOnce({out,mission,meta}) {
  if(existsSync(join(out,'grade.json')))return;
  const result=resultFor(out,meta), lock=join(out,'.grading');
  mkdirSync(lock);
  try{
    if(existsSync(join(out,'grade.json')))return;
    const g=gradeDelivery(result,await grade(mission,result.changes));
    put(out,'grade',g);
    console.log(meta.id,'graded',g.one_shot_pass,g.faults_detected,g.faults_total);
  }finally{rmdirSync(lock)}
}

export function actionFor([action,id,...extra],claimed=dir=>existsSync(dir)) {
  if(action==='--check'&&id===undefined)return {action,ids:Object.keys(baselines)};
  if(action==='--live-selected'&&id===undefined){
    const ids=Object.keys(baselines);
    for(const name of ids)assert.ok(!claimed(slot(name)),name+' already claimed');
    return {action,ids};
  }
  assert.ok(!extra.length&&['--live','--grade','--compare'].includes(action)&&Object.hasOwn(baselines,id),
    'Use --check or one of --live, --grade, --compare with exactly one of F04, F01, F03');
  if(action==='--live')assert.ok(!claimed(slot(id)),id+' already claimed');
  else assert.ok(claimed(slot(id)),'No '+id+' attempt');
  return {action,ids:[id]};
}

async function handle(action,id){
  const out=slot(id), claimed=existsSync(out);
  const ctx=preflight(id,claimed);
  if(action==='--check'){
    console.log(id,'matches its frozen assignment. Already claimed:',claimed);
    if(id==='F04')console.log('Stock passed twice at 16/16, 76.69 to 66.15.',ctx.versions);
  }else if(action==='--compare'){
    const rows=[...ctx.rows,measure(out,'candidate',ctx.meta,ctx.sessions)];
    const csv=[Object.keys(rows[0]),...rows.map(Object.values)].map(row=>row.join(',')).join('\n')+'\n';
    const path=join(out,'comparison.csv');
    if(existsSync(path))assert.equal(readFileSync(path,'utf8'),csv);
    else writeFileSync(path,csv,{flag:'wx'});
    console.table(rows);
  }else{
    if(action==='--live')await run(ctx);
    await gradeOnce(ctx);
  }
}

if(import.meta.main){
  const {action,ids}=actionFor(process.argv.slice(2));
  if(action==='--live-selected'){
    // One shared grader queue bounds resource use. Separate model transports,
    // workspaces, ledgers, signals and result directories for each mission.
    const contexts=ids.map(id=>preflight(id));
    const done=await Promise.allSettled(contexts.map(async ctx=>{
      await run(ctx);
      await gradeOnce(ctx);
    }));
    const errors=done.filter(x=>x.status==='rejected').map(x=>x.reason);
    if(errors.length)throw new AggregateError(errors,'Inspect the individual attempts');
  }else for(const id of ids)await handle(action,id);
}
