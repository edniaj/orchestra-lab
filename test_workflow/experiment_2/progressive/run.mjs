// Three releases crossed with all seven setups. No performance-based stopping.
import {readQuota} from '../workflow_v4/quota.mjs';
import {setTimeout as delay} from 'node:timers/promises';
import {spawn,execFileSync} from 'node:child_process';
import {randomUUID} from 'node:crypto';
import {mkdirSync,readFileSync,writeFileSync,mkdtempSync,existsSync} from 'node:fs';
import {join,resolve,isAbsolute} from 'node:path';
import {tmpdir} from 'node:os';
import {pathToFileURL} from 'node:url';
import {createTelemetry} from '../../runner/telemetry.mjs';
import {openTransport} from '../../runner/transport.mjs';
import {openWorkspace,hash,root} from './workspace.mjs';
import {deliver} from './team.mjs';

const cohort=process.argv[3];
if(!['v4','v5'].includes(cohort)) throw Error('Choose v4 or v5');
const origin=resolve(root,'../workflow_'+cohort);
const guided = row=>row.arm!=='A';
const python=resolve(root,'../../../.benchmarks/opus-env/Scripts/python.exe');
const save=(file,obj)=>writeFileSync(file,JSON.stringify(obj,null,2)+'\n',{flag:'wx',flush:true});
const load=file=>JSON.parse(readFileSync(file,'utf8'));
function requireOk(value,msg){if(!value) throw Error(msg);}
const cmd=(name,args)=>execFileSync(name,args,{cwd:root,windowsHide:true,maxBuffer:64*1024*1024,encoding:'utf8'});
export function prepare(synthetic=false){
  const plan=JSON.parse(cmd(python,['-B','prepare.py',cohort,synthetic?'--synthetic':'--verified']));
  const src=readFileSync(plan.library);
  requireOk(hash(src)===plan.freeze.sources,'Staged ERP source mismatch');
  plan.library=JSON.parse(src);
  return plan;
}

function workerRow(slot){
  return {...slot,attempt_id:slot.slot_id,method:slot.method,
    block:slot.mission+'-'+slot.repeat,workflow:slot.method,workflow_id:slot.arm,
    repo_setup:guided(slot)?'guided':'original',baseline_id:slot.baseline,
    same_setup_codex_id:guided(slot)?slot.mission+'-1-B':slot.baseline};
}
// The host owns eight isolated check slots. A regression supervisor uses two.
let available=8,activeReplays=0;
const waiting=[];
function drain(){
  while(waiting.length && waiting[0].cost<=available){
    if(waiting[0].cost===2 && activeReplays>=2 && activeLeads>0)break;
    const item=waiting.shift();
    available-=item.cost;
    if(item.cost===2)activeReplays++;
    item.start();
  }
}
async function check(packet,op='check'){
  const cost=op==='regression'?2:1;
  await new Promise(start=>{waiting.push({cost,start,priority:cost===2?2:packet.kind==='public'?0:1});waiting.sort((a,b)=>a.priority-b.priority);drain()});
  try{return await childCheck(packet,op)}
  finally{available+=cost;if(cost===2)activeReplays--;drain()}
}
function childCheck(packet,op){
  return new Promise((ok,fail)=>{
    const p=spawn(python,['-B','judge_'+cohort+'.py',op],{cwd:origin,windowsHide:true,stdio:'pipe'});
    const out=[],err=[];
    p.on('error',fail);
    p.stdout.on('data',d=>out.push(d));p.stderr.on('data',d=>err.push(d));
    p.stdin.on('error',fail);
    p.on('close',rc=>{
      if(rc!==0)return fail(Error('Grader failure: '+Buffer.concat(err).toString().slice(-1500)));
      try{
        const value=JSON.parse(Buffer.concat(out));
        if(value.process_error)throw Error('Staged check process failed: '+value.log.slice(-400));
        ok(value);
      }catch(e){fail(e);}
    });
    p.stdin.end(JSON.stringify(packet));
  });
}

export async function execute(plan,slot,base,clientFactory,codex,leadClosed=()=>{}){
  const row=workerRow(slot),mission=row.mission, manifest=plan.freeze;
  const project=plan.projects[mission],map=guided(row)?manifest.map:'';
  const research=manifest.research[row.arm]??'';
  const library=map?{...plan.library,...plan.guides}:plan.library;
  const starter=map?{...project.starter,...plan.appGuides}:project.starter;
  const ws=openWorkspace({...project,starter,library,map});
  requireOk(Boolean(map)===Boolean(ws.get('trytond/DIRECTORY.md')) &&
    Boolean(map)===Boolean(ws.get('handoff/DIRECTORY.md')) &&
    Boolean(map)===Boolean(ws.get('django/DIRECTORY.md')), 'Directory map mismatch');
  const guideHash=map?manifest.guidance.package:null;
  const dir=join(base,row.slot_id),cwd=join(dir,'empty');
  mkdirSync(dir);mkdirSync(cwd);
  const runId=randomUUID(), model=manifest.model, limits=manifest.limits;
  const meta={row,runId,guideHash,block_id:plan.block,model,cli:manifest.cli,effort:'medium',
    trigger:null,limits,started:new Date().toISOString(),revision:ws.revision(),
    fixture:manifest.fixtures[mission],source_hash:manifest.sources,package_hash:manifest.package};
  save(join(dir,'manifest.json'),meta);
  const cancel=new AbortController();
  const stop=reason=>{if(!cancel.signal.aborted)cancel.abort(Error(reason));};
  const t=createTelemetry({dir,runId,row,model,trigger:null,limits,onLimit:stop});
  const timer=setTimeout(()=>stop('wall_limit'),limits.wall_ms);
  const result={status:'infrastructure_failure',owner_interventions:0,one_shot_pass:false};
  const pending=new Set();
  let client,seq=0,issue=false;
  const runSuite=(stage,changes,kind)=>check({mission,image:manifest.images[mission],stage,changes,kind,fingerprint:meta.fixture});
  function runChecks(snapshot,label,id,stage){
    const file='visible-'+(++seq)+'.json';
    const work=(async()=>{
      t.event('check_start',{worker_id:id,path:file,revision:snapshot.revision(),ordinal:stage,label});
      const g=await runSuite(stage,snapshot.changesFromBaseline(),'public');
      save(join(dir,file),g);
      t.event('check_end',{worker_id:id,path:file,status:g.passed?'pass':'did_not_pass',
        duration_ms:g.duration_ms,revision:snapshot.revision(),ordinal:stage});
      return (g.passed?'PASS':'DID NOT PASS')+'\n'+g.log.slice(-12000);
    })().catch(e=>{result.check_failure=e.message;stop('infrastructure_failure');return 'Check unavailable';});
    pending.add(work);
    work.finally(()=>pending.delete(work));
    return work;
  }
  try{
    client=await clientFactory({cwd,codex,model,effort:'medium',trigger:null,signal:cancel.signal,
      onIsolation:(id,d)=>t.event('isolation',{worker_id:id,...d}),
      onMeterIssue:(id,reason)=>{issue=true;t.event('meter_issue',{worker_id:id,reason});},
      onUsage:(id,metrics)=>t.usage(id,metrics),onCompaction:id=>t.compaction(id)});
    const transport={run(packet){
      const {instructions,prompt}=packet;
      requireOk(!/hidden\/|acceptance_suite|SCENARIO\.md/i.test(instructions),'Unexpected instructions');
      requireOk(map?instructions.endsWith(map):!instructions.includes('AGENTS.md'),'Map mismatch');
      requireOk(prompt.includes(manifest.delivery),'Shared requirements missing');
      if(packet.workerId==='lead'){
        requireOk(!project.briefs.slice(1).some(b=>prompt.includes(b)),'Later brief leaked');
        requireOk(row.arm==='X'?prompt.includes('\n\nResearch handoff\n'):(!research||prompt.endsWith(research)),'Wrong recipe');
      }
      if(packet.workerId==='lead-research')requireOk(row.arm==='X'&&prompt.endsWith(research),'Unexpected handoff');
      return client.run(packet);
    }};
    const submission=await deliver({row,workspace:ws,briefs:project.briefs,delivery:manifest.delivery,
      research,telemetry:t,transport,dir,runChecks,signal:cancel.signal});
    await client.close();
    leadClosed();
    Object.assign(result,submission);
    if(!submission.submitted)result.status='no_submission';
    else{
      t.event('verification_start',{revision:ws.revision()});
      const start=performance.now(),patch=ws.diff();
      const tests=patch.filter(c=>/^exchange\/test_\w+\.py$/.test(c.path) && c.before===null);
      const pub=await runSuite(4,patch,'public');
      const priv=await runSuite(4,patch,'private');
      const history=[];
      for(let s=1;s<=3;s++){
        const {changes}=load(join(dir,'release-'+s+'.json'));
        history.push({...await runSuite(s,changes,'private'),stage:s});
      }
      const regression=tests.length?await runSuite(4,tests,'regressions'):null;
      const passedTests=new Set(pub.checks.filter(c=>c.status==='pass'&&/^exchange\.test_/.test(c.id)).map(c=>c.id));
      const regression_v2=await check({mission,image:manifest.images[mission],fingerprint:meta.fixture,tests,
        passedTests:[...passedTests],starter:regression},'regression');
      const detects=regression_v2.detects;
      const grade={public:pub,private:priv,history,regressions:regression,regression_v2,detects};
      save(join(dir,'evaluation.json'),grade);
      result.verification_ms=Math.round(performance.now()-start);
      result.regression_added=passedTests.size>0;
      result.regression_detects=detects;
      const checks=pub.checks.concat(priv.checks);
      result.checks_passed=checks.filter(c=>c.status==='pass').length;
      result.checks_failed=checks.length-result.checks_passed;
      result.one_shot_pass=pub.passed && priv.passed && detects;
      result.status=result.one_shot_pass?'verified':'did_not_pass';
      result.review_required=true;
      t.event('verification_end',{duration_ms:result.verification_ms,status:result.status});
    }
  }catch(error){result.failure=String(error.message).split('\n')[0].slice(0,500);}
  finally{await client?.close();await Promise.allSettled([...pending]);clearTimeout(timer);}
  if(cancel.signal.aborted){result.status=cancel.signal.reason.message;result.one_shot_pass=false;}
  if(issue)result.protocol_deviation='incomplete_usage';
  const summary=t.finish(result);
  if(summary.protocol_deviation){result.status='infrastructure_failure';result.one_shot_pass=false;}
  save(join(dir,'result.json'),{...summary,...result});
  return result;
}


let activeLeads=0;
export const base=join(process.env.LOCALAPPDATA,'orchestra-2412','progressive-'+cohort);
const receipt=join(root,cohort,'matched-offline.json');
async function verify(plan){
  const base=mkdtempSync(join(tmpdir(),'workflow-check-'));
  for (const slot of plan.freeze.rows) {
    const roles=[];
    const fake=async opts=>({async close(){},async run({call,workerId}){
      roles.push(workerId);
      for(const path of ['trytond/DIRECTORY.md','django/DIRECTORY.md','django_checkout/DIRECTORY.md','handoff/DIRECTORY.md','public/DIRECTORY.md']){
        const body=plan.guides[path]??plan.appGuides[path];
        let s=null;
        try{s=await call('read_file',{path});}
        catch(e){if(guided(slot)||e.message!=='No repository text file at '+path)throw e}
        requireOk(Boolean(body)&&(guided(slot)?s?.includes(body.split('\n')[0]):s===null),'Guide exposure mismatch '+slot.slot_id+' '+path);
      }
      opts.onUsage(workerId,{input_tokens:1000,output_tokens:100,cached_input_tokens:0,window_tokens:258400});
      if(workerId==='lead-research')return 'Offline handoff';
      for(let i=2;i<=4;i++) requireOk((await call('next_request',{})).startsWith('Request '+i+' of 4'),'Bad release');
      return 'Empty submission';
    }});
    const trial=await execute(plan,slot,base,fake,'offline');
    requireOk(trial.status==='no_submission' && trial.requests_seen===4,'Bad rehearsal '+JSON.stringify(trial));
    requireOk(roles.join('|')===(slot.arm==='X'?'lead-research|lead':'lead'),'Incorrect roles');
  }
  const stamp={protocol:plan.block,slots:plan.freeze.rows.map(r=>r.slot_id)};
  if(!existsSync(receipt))save(receipt,stamp);
  requireOk(load(receipt).protocol===plan.block,'Previous receipt has a different protocol');
  console.log('Verified all 21 setups and no-op rejection',plan.block);
}
async function admitted(codex){
  let failures=0;
  for(;;){
    try{
      const q=await readQuota(codex);
      requireOk(q.windows.length>0,'Missing usage window');
      if(!q.blocked && !q.reached)return;
      failures=0;
      console.log('Admissions paused pending official account refresh',new Date().toISOString());
      await delay(180000);
    }catch{
      if(++failures===4)throw new Error('Account status unavailable');
      await delay(15000);
    }
  }
}

async function main(){
  const [action,selected,codex,...other]=process.argv.slice(2);
  requireOk(['--verify','--launch','--resume'].includes(action)&& !other.length,'Invalid action');
  const plan=prepare(false),slots=plan.freeze.rows;
  requireOk(slots.length===21 && new Set(slots.map(r=>r.slot_id)).size===21,'Assignment mismatch');
  if(action==='--verify')return verify(plan);
  requireOk(load(receipt).protocol===plan.block && Object.keys(plan.freeze.controls).length===6,'Unverified protocol');
  requireOk(isAbsolute(codex) && cmd(codex,['--version']).trim()===plan.freeze.cli,'CLI changed');
  if(action==='--launch'){
    mkdirSync(base);
    save(join(base,'protocol.json'),plan.freeze);
  } else {
    requireOk(JSON.stringify(load(join(base,'protocol.json')))===JSON.stringify(plan.freeze),'Changed block');
    for(const s of slots) if(existsSync(join(base,s.slot_id))){
      requireOk(existsSync(join(base,s.slot_id,'result.json')),'Preserve in-progress or interrupted attempts');
    }
  }
  console.log('Protocol',plan.block);
  const started=[];
  let incident=false;
  for(const mission of Object.keys(plan.freeze.domains)){
    const group=slots.filter(s=>s.mission===mission && !existsSync(join(base,s.slot_id)));
    if(!group.length)continue;
    // At most 14 active clients, while closed submissions are graded in the background.
    while(activeLeads+group.length>14&&!incident)await delay(2000);
    if(incident)break;
    await admitted(codex);
    if(incident)break;
    for(const s of group){
      const task=(async()=>{
        activeLeads++;
        let released=false;
        const done=()=>{if(!released){activeLeads--;released=true;drain()}};
        console.log(new Date().toISOString(),s.slot_id,'starting');
        try {
          const result=await execute(plan,s,base,openTransport,codex,done);
          console.log(new Date().toISOString(),s.slot_id,result.status);
          if(result.status==='infrastructure_failure')incident=true;
        }catch(e){console.log(s.slot_id,String(e).slice(0,300));incident=true}
        finally{done()}
      })();
      started.push(task);
    }
  }
  await Promise.allSettled(started);
  requireOk(!incident,'Incident requires review. All existing attempts retained.');
  requireOk(slots.every(s=>existsSync(join(base,s.slot_id,'result.json'))),'Missing results');
  console.log('All 21 attempts completed');
}
if(process.argv[1] && pathToFileURL(resolve(process.argv[1])).href===import.meta.url)
  main().catch(e=>{console.error(e);process.exitCode=1});
