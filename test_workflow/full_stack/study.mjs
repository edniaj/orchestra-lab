// One confirmed request bundle per arm, on the original verified virtual project.
import {mkdtempDisposable} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {createHash} from 'node:crypto';
import {appendFileSync,existsSync,mkdirSync,readFileSync,renameSync,writeFileSync,readdirSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import {openTransport} from '../runner/transport.mjs';
import {digest,validateTree} from '../../orchestra/snapshot.mjs';
import {changedPaths} from '../../orchestra/run.mjs';
import {loadMission,checkPublic,grade} from './grader.mjs';
import {assertEditable,projectTools,runCodex} from './codex.mjs';
import {auth,native} from './native.mjs';
import manifest from './missions.json' with {type:'json'};

const here=import.meta.dirname, root=join(here,'results');
const arms=['codex','orchestra','pstack'], ids=manifest.missions.map(m=>m.id);
const cli=process.env.CLAUDE_LOCAL_EXE;
const sha=value=>createHash('sha256').update(value).digest('hex');
const read=path=>JSON.parse(readFileSync(path,'utf8'));
const put=(dir,name,row)=>{
  const file=join(dir,name);
  writeFileSync(file+'.tmp',JSON.stringify(row,null,2),{flush:true});
  renameSync(file+'.tmp',file);
};
const info=(...xs)=>console.log(new Date().toISOString(),...xs);
export function bundle(m) {
  const files=new Map();
  if(m.briefs.length!==4 || m.updates.length!==4)throw Error('Expected four requests');
  for(const dict of [m.library,m.starter,...m.updates])for(const [p,text] of Object.entries(dict)){
    if(files.has(p)||/(^|\/)(SCENARIO|DIRECTORY|AGENTS|SKILL)\.md$/i.test(p))throw Error('Duplicate path or study guidance: '+p);
    files.set(p,Buffer.from(text));
  }
  validateTree(files);
  const prompt=[m.delivery,'Here are the four owner requests in chronological order. Deliver them together and reconcile later corrections.',
    ...m.briefs.map((s,i)=>'Request '+(i+1)+'\n'+s),
    'You may edit existing Python sources under trytond/modules/, trytond/model/, django/ and handoff/intake.py. Package initializers, handoff schema, test and tests directories, supplied tests, django_checkout/ and business records are read-only. Add regression tests in exchange/test_*.py. Use forward slashes.',
    'Visible checks use an ephemeral preconfigured Django handoff app and a Tryton database. Tryton @with_transaction() is available. No module activation is needed.',
    'Use run_checks for visible tests. Report the checks and observations you rely on. Do not include private reasoning.'
  ].join('\n\n');
  return {files,prompt,revision:digest(files),request_sha256:sha(prompt)};
}
export function diff(base,files){
  return changedPaths(base,files).map(path=>{
    assertEditable(base,path);
    return {path,before:base.has(path)?base.get(path).toString():null,after:files.get(path).toString()};
  });
}
export function ledger(limits,ctl){
  let input=0,output=0;
  return function log(r){
    if(r.kind==='usage'){
      if(!Number.isSafeInteger(r.input)||!Number.isSafeInteger(r.output))ctl.abort(Error('Missing token count'));
      input+=r.input;
      output+=r.output;
    }
    if(r.kind==='result'&&r.usage){
      const u=r.usage;
      input=Math.max(input,(u.input_tokens??0)+(u.cache_read_input_tokens??0)+(u.cache_creation_input_tokens??0));
      output=Math.max(output,u.output_tokens??0);
    }
    if(r.kind==='result'&&r.modelUsage){
      let allInput=0,allOutput=0;
      for(const u of Object.values(r.modelUsage)){
        allInput+=u.inputTokens+(u.cacheReadInputTokens??0)+(u.cacheCreationInputTokens??0);
        allOutput+=u.outputTokens;
      }
      if(!Number.isSafeInteger(allInput)||!Number.isSafeInteger(allOutput))ctl.abort(Error('Missing token count'));
      input=Math.max(input,allInput);
      output=Math.max(output,allOutput);
    }
    if(input>limits.input||output>limits.output)ctl.abort(Error('Token budget exhausted'));
  };
}
// Limit the number of simultaneous model sessions per task. The research lead
// may be waiting on up to three child threads while holding its own seat.
function limit(client,signal){
  const waiting=[];
  let active=0;
  return {async run(job){
    if(!job.workerId.startsWith('research-')){
      if(active>=3)await new Promise(resolve=>waiting.push(resolve));
      else active++;
      try{signal.throwIfAborted();return await client.run(job)}
      finally{if(waiting.length)waiting.shift()();else active--}
    }
    return client.run(job);
  }};
}

export async function retain(work,log){
  let completed;
  try{await work(value=>{completed=value});}
  catch(error){
    if(!completed)throw error;
    log({kind:'cleanup-failed',message:error.message.slice(0,200)});
  }
  if(!completed)throw Error('Missing result');
  return completed;
}
export function storeResult(dir,result,write=put){
  // Retry the local write, never the participant.
  try{write(dir,'result.json',result);}
  catch{write(dir,'result.json',result);}
}
async function attempt(id,arm){
  const m=loadMission(id);
  const {files:base,prompt,revision,request_sha256}=bundle(m);
  const dir=join(root,id+'-'+arm);
  const model=arm==='pstack'?'claude-opus-5-6':m.model;
  mkdirSync(dir); // Exclusive first attempt. Never overwrite, even after interruption.
  const start=Date.now(),ctl=new AbortController(),signal=ctl.signal;
  const timer=setTimeout(()=>ctl.abort(Error('Wall time exhausted')),m.limits.wall_ms);
  const meter=ledger(m.limits,ctl);
  const event=r=>{
    appendFileSync(join(dir,'events.jsonl'),JSON.stringify({ms:Date.now()-start,...r})+'\n');
    meter(r);
  };
  const record={event,save:state=>put(dir,'state.json',state),
    check:row=>appendFileSync(join(dir,'checks.jsonl'),JSON.stringify(row)+'\n')};
  const checks=async files=>{
    const changes=diff(base,files);
    try{return await checkPublic(m,4,changes);}
    catch(error){
      ctl.abort(Error('Public grader unavailable'));
      throw error;
    }
  };
  const meta={id,arm,title:m.title,model,revision,request_sha256,limits:m.limits,started:new Date(start).toISOString()};
  put(dir,'assignment.json',{...meta,prompt});
  info('started',id,arm);
  let files=new Map(base),report='',status='error',submitted=false,playbook,cause;
  try {
    if(arm==='pstack'){
      const workspace=projectTools({files,base,check:async snapshot=>{
        const result=await checks(snapshot);
        record.check({stage:'native',id:0,revision:digest(snapshot),...result});
        return result;
      }});
      const call=async (tool,args)=>{
        signal.throwIfAborted();
        try{
          const result=await workspace.call(tool,args);
          event({tool,path:args.path,chars:result.length});
          return result;
        }catch(error){event({tool,path:args.path,failed:true});throw error}
      };
      ({report,playbook}=await retain(done=>native({cli,tools:workspace.tools,call,prompt,signal,log:event,model,
          onComplete:value=>{signal.throwIfAborted();clearTimeout(timer);done(value)}}),event));
      submitted=!!report.trim()&&changedPaths(base,files).length>0;
      status=submitted?'submitted':'incomplete';
    } else {
      ({files,report,status,submitted,cause}=await retain(async done=>{
      await using tmp=await mkdtempDisposable(join(tmpdir(),'fs-codex-'));
      const client=await openTransport({cwd:tmp.path,model,effort:'medium',trigger:null,signal,codex:'codex',
        onUsage:(worker,u)=>event({kind:'usage',worker,input:u.input_tokens,cached:u.cached_input_tokens,output:u.output_tokens,window:u.window_tokens,model,...u}),
        onMeterIssue:(worker,reason)=>event({kind:'meter-issue',worker,reason}),
        onIsolation:(worker,data)=>event({kind:'isolation',worker,...data}),
        onCompaction:worker=>event({kind:'compaction',worker})});
      try{
        const value=await runCodex({arm,files:base,prompt,model,signal,checks,record,client:limit(client,signal)});
        signal.throwIfAborted();
        clearTimeout(timer);
        done(value);
      }finally{await client.close()}
      },event));
    }
    signal.throwIfAborted();
  } catch(error) {
    status=signal.aborted?'stopped':'error';
    cause=/budget exhausted|Wall time exhausted/.test(signal.reason?.message??'')?'budget':'infrastructure';
    submitted=false;
    event({kind:'failure',message:String(signal.reason?.message||error.message).slice(0,380)});
  }finally{clearTimeout(timer)}
  const changes=diff(base,files);
  const result={...meta,elapsed_ms:Date.now()-start,status,submitted,playbook,report,changes,cause:cause??(submitted?null:'task')};
  storeResult(dir,result);
  info('finished',id,arm,status,changes.length);
  return result;
}
export function gradeDelivery(result,g) {
  return {...g,submitted:result.submitted,diagnostic_pass:g.one_shot_pass,
    one_shot_pass:result.submitted===true && g.one_shot_pass===true};
}
async function score(row) {
  const {id,arm,changes}=row;
  const dir=join(root,id+'-'+arm);
  if(existsSync(join(dir,'grade.json')))return;
  const g=gradeDelivery(row,await grade(loadMission(id),changes));
  put(dir,'grade.json',g);
  info('scored',id,arm,g.one_shot_pass,g.faults_detected,g.faults_total);
}
function protocol(){
  const hashes={};
  hashes['./export.mjs']=sha(readFileSync(join(here,'export.mjs')));
  for(const [folder,pattern] of [['.',/^(study|codex|bridge|native|grader|claude-pack)\.mjs$|^(missions|claude-pack\.lock)\.json$/],['../../orchestra',/^(?!.*\.test\.).*\.mjs$/],['../../app',/^(workflow-principles|lessons.*)\.js$/],['../../workflow',/^research\.(md|mjs)$/],['../../vendor',/^pstack.lock.json$/],['../runner',/^transport.mjs$/]])
    for(const f of readdirSync(join(here,folder)).sort().filter(f=>pattern.test(f)))hashes[folder+'/'+f]=sha(readFileSync(join(here,folder,f)));
  const packages=ids.map(id=>{
    const m=loadMission(id),b=bundle(m);
    return {id,revision:b.revision,request:b.request_sha256,files:b.files.size,participant:m.participant_sha256,model:m.model,limits:m.limits};
  });
  return {arms,packages,hashes,version:1,compaction:'default',briefs:'all four in order at start',effort:'medium'};
}
async function main(action){
  if(action==='--grade'){
    for(const id of ids)for(const arm of arms){
      const path=join(root,id+'-'+arm,'result.json');
      if(existsSync(path))await score(read(path));
    }
    return;
  }
  const current=protocol();
  if(action==='--check'){
    for(const p of current.packages)info(p.id,p.files,p.revision.slice(0,10),p.request.slice(0,10));
    return;
  }
  if(action!=='--live')throw Error('Use --check, --live or --grade');
  auth(cli);
  if(execFileSync('codex',['--version'],{encoding:'utf8',windowsHide:true}).trim()!==loadMission(ids[0]).cli)throw Error('CLI revision changed');
  mkdirSync(root,{recursive:true});
  const protocolPath=join(root,'protocol.json');
  if(!existsSync(protocolPath))writeFileSync(protocolPath,JSON.stringify(current,null,2),{flag:'wx'});
  if(JSON.stringify(read(protocolPath))!==JSON.stringify(current))throw Error('Study code or packages changed');
  const gradeJobs=[];
  const queue=async arm=>{
    const jobs=[...ids];
    let stopped=false;
    async function lane(){
      while(!stopped&&jobs.length){
        const id=jobs.shift(),path=join(root,id+'-'+arm);
        if(existsSync(path))continue;
        let result;
        try{result=await attempt(id,arm);}
        catch(error){
          info('Host error. Preserve this slot for inspection.',id,arm,error.message);
          stopped=true;
          process.exitCode=1;
          return;
        }
        gradeJobs.push(score(result).catch(e=>{info('grade pending',id,arm,e.message);process.exitCode=1}));
        if(['stopped','error','failed'].includes(result.status)){
          const log=readFileSync(join(path,'events.jsonl'),'utf8');
          if(result.cause==='infrastructure'||/subscription capacity|login required|isolation failed|overage":true|rate.limit.exceeded|plugin or project tools unavailable/i.test(log)){
            stopped=true;
            info('Host unavailable. Pausing further work for',arm,jobs);
            process.exitCode=1;
          }
        }
      }
    }
    await Promise.all([lane(),lane()]);
  };
  await Promise.all(arms.map(queue));
  await Promise.all(gradeJobs);
}
if(import.meta.main)await main(process.argv[2]);
