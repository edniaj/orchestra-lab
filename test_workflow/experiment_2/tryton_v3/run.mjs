// Nine first submissions in one Tryton and Django block. No performance gate or retries.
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

const python=resolve(root,'../../../.benchmarks/opus-env/Scripts/python.exe');
const save=(file,obj)=>writeFileSync(file,JSON.stringify(obj,null,2)+'\n',{flag:'wx',flush:true});
const load=file=>JSON.parse(readFileSync(file,'utf8'));
function requireOk(value,msg){if(!value) throw Error(msg);}
const cmd=(name,args)=>execFileSync(name,args,{cwd:root,windowsHide:true,maxBuffer:64*1024*1024,encoding:'utf8'});
export function prepare(synthetic=false){
  const plan=JSON.parse(cmd(python,['-B','plan.py',synthetic?'--synthetic':'--verified']));
  const src=readFileSync(plan.library);
  requireOk(hash(src)===plan.freeze.sources,'Staged ERP source mismatch');
  plan.library=JSON.parse(src);
  return plan;
}

function workerRow(slot){
  return {...slot,attempt_id:slot.slot_id,method:slot.arm==='C'?'v1':'codex',
    block:slot.mission+'-'+slot.repeat,workflow:slot.method,workflow_id:slot.arm,
    repo_setup:slot.arm==='B'?'guided':'original',baseline_id:slot.baseline,
    same_setup_codex_id:slot.arm==='B'?slot.slot_id:slot.baseline};
}
// The host owns eight isolated check slots. A regression supervisor uses two.
let available=8;
const waiting=[];
function drain(){
  while(waiting.length && waiting[0].cost<=available){
    const item=waiting.shift();
    available-=item.cost;
    item.start();
  }
}
async function check(packet,op='check'){
  const cost=op==='regression'?2:1;
  await new Promise(start=>{waiting.push({cost,start});drain()});
  try{return await childCheck(packet,op)}
  finally{available+=cost;drain()}
}
function childCheck(packet,op){
  return new Promise((ok,fail)=>{
    const p=spawn(python,['-B','grade.py',op],{cwd:root,windowsHide:true,stdio:'pipe'});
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

export async function execute(plan,slot,base,clientFactory,codex){
  const row=workerRow(slot),mission=row.mission, manifest=plan.freeze;
  const project=plan.projects[mission],map=row.arm==='B'?manifest.map:'';
  const research=row.arm==='C'?manifest.research:'';
  const ws=openWorkspace({...project,library:plan.library,map});
  const dir=join(base,row.slot_id),cwd=join(dir,'empty');
  mkdirSync(dir);mkdirSync(cwd);
  const runId=randomUUID(), model=manifest.model, limits=manifest.limits;
  const meta={row,runId,block_id:plan.block,model,cli:manifest.cli,effort:'medium',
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
        requireOk(row.arm==='C'?prompt.endsWith(research):!research,'Wrong recipe');
      }
      return client.run(packet);
    }};
    const submission=await deliver({row,workspace:ws,briefs:project.briefs,delivery:manifest.delivery,
      research,telemetry:t,transport,dir,runChecks,signal:cancel.signal});
    await client.close();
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

// Control with the same protocol, checks and data flow but no transport process.
async function offline(plan){
  const base=mkdtempSync(join(tmpdir(),'opus-dry-'));
  const fake=async opts=>({async close(){},async run({workerId,call}){
    opts.onUsage(workerId,{input_tokens:1000,output_tokens:100,cached_input_tokens:0,window_tokens:258400});
    const paths=await call('search_repo',{prefix:'handoff/',query:''});
    requireOk(paths.includes('handoff/intake.py'),'Missing desk application');
    await call('write_file',{path:'exchange/test_observation.py',content:
      'import unittest\nclass Check(unittest.TestCase):\n    def test_constant(self): self.assertEqual(3,3)\n'});
    const visible=await call('run_checks',{});
    requireOk(visible.startsWith('PASS'),'Non-sales starter unexpectedly failed '+visible.slice(-300));
    for(let n=2;n<=4;n++){
      const message=await call('next_request',{summary:'Offline control'});
      requireOk(message.startsWith('Request '+n+' of 4'),'Stage error');
    }
    return 'Offline control. No repair made.';
  }});
  for (const slot of plan.freeze.rows){
    const ws=openWorkspace({...plan.projects[slot.mission],library:plan.library,map:slot.arm==='B'?plan.freeze.map:''});
    requireOk(ws.stage===1,'Invalid starting stage');
  }
  const slot=plan.freeze.rows.find(row=>row.mission==='P05' && row.arm==='A');
  const negative=async opts=>({async close(){},async run({call,workerId}){
    opts.onUsage(workerId,{input_tokens:1000,output_tokens:100,cached_input_tokens:0,window_tokens:258400});
    for(let i=2;i<=4;i++)requireOk((await call('next_request',{})).startsWith('Request '+i+' of 4'),'Bad release');
    return 'No submission';
  }});
  for(const q of plan.freeze.rows.filter(r=>r!==slot)){
    const trial=await execute(plan,q,base,negative,'offline');
    requireOk(trial.status==='no_submission' && trial.requests_seen===4,'Wrong setup '+q.slot_id+JSON.stringify(trial));
  }
  const result=await execute(plan,slot,base,fake,'offline');
  requireOk(result.status==='did_not_pass' && result.requests_seen===4 && !result.regression_detects,
    'Smoke test must reject no-op '+JSON.stringify(result));
  const evidence=load(join(base,slot.slot_id,'evaluation.json')).regression_v2;
  requireOk(evidence.portable_ids.length===1 && !evidence.mutant_detects &&
    Object.keys(evidence.mutants).length>0, 'Incomplete replay');
  console.log('Rejected vacuous test and saved four revisions. '+base);
}

const base=join(process.env.LOCALAPPDATA,'orchestra-2412','tryton-django-v3');
const receipt=join(root,'checks','matched-offline.json');
export function smokeId(plan){
  const {controls,...rest}=plan.freeze;
  return hash(JSON.stringify(rest));
}
async function main(){
  const [action,codex,...other]=process.argv.slice(2);
  requireOk(['--verify','--matched'].includes(action) && !other.length,'Invalid action');
  const plan=prepare(action==='--verify');
  const eligible=plan.freeze.rows;
  requireOk(eligible.length===9 && eligible.every(s=>s.phase==='scored' && 'ABC'.includes(s.arm) &&
     s.repeat==='1' && s.effort==='medium' && s.compaction==='default') &&
     new Set(eligible.map(r=>r.slot_id)).size===9,'Invalid comparison');
  if(action==='--verify'){
    await offline(plan);
    if(!existsSync(receipt))save(receipt,{scope:smokeId(plan)});
    requireOk(load(receipt).scope===smokeId(plan),'Offline receipt drift');
    console.log('Offline end-to-end scope',smokeId(plan));
    return;
  }
  requireOk(isAbsolute(codex) && cmd(codex,['--version']).trim()===plan.freeze.cli,'Unexpected CLI');
  requireOk(load(receipt).scope===smokeId(plan) &&
    Object.keys(plan.freeze.controls).length===3,'Unverified protocol');
  mkdirSync(base);
  save(join(base,'protocol.json'),plan.freeze);
  console.log('Matched nine-attempt cohort',plan.block);
  const all=await Promise.allSettled(eligible.map(async slot=>{
    console.log(new Date().toISOString(), slot.slot_id, plan.freeze.domains[slot.mission],'starting');
    const result=await execute(plan,slot,base,openTransport,codex);
    console.log(new Date().toISOString(),slot.slot_id,result.status);
    requireOk(result.status!=='infrastructure_failure','Inspect '+slot.slot_id);
  }));
  for(const result of all) if(result.status==='rejected') throw result.reason;
}

if(process.argv[1] && pathToFileURL(resolve(process.argv[1])).href===import.meta.url){
  main().catch(e=>{console.error(e);process.exitCode=1;});
}
