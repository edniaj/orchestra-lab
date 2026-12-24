// Single, separate confirmation. Never launch another arm or overwrite a trial.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,appendFileSync,mkdirSync,existsSync,renameSync} from 'node:fs';
import {mkdtempDisposable} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {bundle,diff,ledger,gradeDelivery,retain} from '../full_stack/study.mjs';
import {loadMission,checkPublic,grade} from '../full_stack/grader.mjs';
import {runCodex} from '../full_stack/codex.mjs';
import {openTransport} from '../runner/transport.mjs';

const root=import.meta.dirname, study=join(root,'../full_stack'), out=join(root,'F01-orchestra');
const read=file=>JSON.parse(readFileSync(file,'utf8'));
const sha=path=>createHash('sha256').update(readFileSync(path)).digest('hex');
const put=(name,data)=>{
  const file=join(out,name+'.json');
  writeFileSync(file+'.tmp',JSON.stringify(data,null,2),{flush:true});
  renameSync(file+'.tmp',file);
};
const id='F01',arm='orchestra',action=process.argv[2];
assert.ok(['--check','--live','--grade'].includes(action));
const protocol=join(study,'results/protocol.json');
assert.equal(sha(protocol),'8b16d83f76879457b67167062b98836ec95edf0591076f42a3e0cee9adede100');
const {hashes,packages}=read(protocol);
const changes={};
for(const [name,original] of Object.entries(hashes)){
  const current=sha(join(study,name));
  if(current===original)continue;
  assert.ok(['../../orchestra/skills.mjs','../../orchestra/agents.mjs'].includes(name),name);
  assert.equal(sha(join(study,'snapshot',name.slice(6)+'.txt')),original);
  changes[name]={original,current};
}
assert.equal(Object.keys(changes).length,2);
const mission=loadMission(id),{files:base,prompt,revision,request_sha256}=bundle(mission);
const old=read(join(study,'results/F01-orchestra/assignment.json'));
const {model,limits}=mission;
const meta={id,arm,title:mission.title,model,revision,request_sha256,limits,prompt};
for(const key of Object.keys(meta))assert.deepEqual(meta[key],old[key],key);
for(const p of packages)for(const a of ['codex','pstack','orchestra'])
  assert.ok(existsSync(join(study,'results',p.id+'-'+a,'grade.json')),'Original benchmark still running');
console.log('F01 matched the frozen brief, files, model and limits. Default compaction, medium effort.');
if(action==='--check')process.exit(0);

// Same three worker seats and separate waiting research lead as full_stack/study.mjs.
function limit(client,signal){
  let active=0;
  const waiting=[];
  return {async run(job){
    if(job.workerId.startsWith('research-'))return client.run(job);
    if(active>=3)await new Promise(start=>waiting.push(start));
    else active++;
    try{signal.throwIfAborted();return await client.run(job)}
    finally{if(waiting.length)waiting.shift()();else active--}
  }};
}

async function run(){
  mkdirSync(out);
  const start=Date.now(),ctl=new AbortController(),signal=ctl.signal;
  const meter=ledger(limits,ctl);
  const log=(name,r)=>appendFileSync(join(out,name+'.jsonl'),JSON.stringify(r)+'\n');
  const event=r=>{log('events',{ms:Date.now()-start,...r});meter(r)};
  const record={event,save:x=>put('state',x),check:r=>log('checks',r)};
  const checks=async files=>{
    try{return await checkPublic(mission,4,diff(base,files))}
    catch(e){ctl.abort(Error('Public grader unavailable'));throw e}
  };
  const assignment={...meta,started:new Date(start).toISOString()};
  put('assignment',assignment);
  put('versions',{protocol:sha(protocol),changes,launcher:sha(import.meta.filename),model,effort:'medium',compaction:'default'});
  const timer=setTimeout(()=>ctl.abort(Error('Time budget exhausted')),limits.wall_ms);
  try{
    const value=await retain(async done=>{
      await using tmp=await mkdtempDisposable(join(tmpdir(),'orchestra-cost-'));
      const client=await openTransport({cwd:tmp.path,model,effort:'medium',trigger:null,signal,codex:'codex',
        onUsage:(worker,u)=>event({kind:'usage',worker,input:u.input_tokens,cached:u.cached_input_tokens,
          output:u.output_tokens,window:u.window_tokens,model,...u}),
        onMeterIssue:(worker,reason)=>event({kind:'meter-issue',worker,reason}),
        onIsolation:(worker,data)=>event({kind:'isolation',worker,...data}),
        onCompaction:worker=>event({kind:'compaction',worker})});
      try{
        const candidate=await runCodex({arm,files:base,prompt,model,signal,checks,record,client:limit(client,signal)});
        signal.throwIfAborted();clearTimeout(timer);done(candidate);
      }finally{await client.close()}
    },event);
    const {files,...result}=value;
    put('result',{...assignment,elapsed_ms:Date.now()-start,...result,changes:diff(base,files)});
    console.log('One stock attempt finished',result.status);
  }catch(e){
    event({kind:'failure',message:String(e.message).slice(0,300)});throw e;
  }finally{clearTimeout(timer)}
}

if(action==='--live')await run();
if(!existsSync(join(out,'grade.json'))){
  const result=read(join(out,'result.json'));
  assert.equal(result.revision,revision);
  assert.equal(result.request_sha256,request_sha256);
  if(result.cause==='infrastructure')throw Error('Infrastructure failure. No performance score.');
  const g=gradeDelivery(result,await grade(mission,result.changes));
  put('grade',g);
  console.log('Graded',g.one_shot_pass,g.faults_detected,g.faults_total);
}
