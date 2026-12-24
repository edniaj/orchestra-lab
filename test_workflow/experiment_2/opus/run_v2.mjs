// Versioned runner. The archived run.mjs remains pinned to the original block.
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
export function prepare(){
  const plan=JSON.parse(cmd(python,['-B','study_v2.py','prepare']));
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
function check(packet,op='check'){
  return new Promise((ok,fail)=>{
    const p=spawn(python,['-B','study_v2.py',op],{cwd:root,windowsHide:true,stdio:'pipe'});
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
  const runSuite=(stage,changes,kind)=>check({mission,stage,changes,kind,fingerprint:meta.fixture});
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
      const regression_v2=await check({mission,fingerprint:meta.fixture,tests,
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
    const paths=await call('search_repo',{prefix:'exchange/',query:''});
    requireOk(paths.includes('exchange/erp.py'),'No exchange adapter');
    await call('write_file',{path:'exchange/test_observation.py',content:
      'import unittest\nclass Check(unittest.TestCase):\n    def test_constant(self): self.assertEqual(3,3)\n'});
    const visible=await call('run_checks',{});
    requireOk(visible.startsWith('PASS'),'Visible starter check failed: '+visible.slice(-300));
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
  const probes=[plan.freeze.rows[0],...['A','B','C'].map(arm=>
    plan.freeze.rows.find(s=>s.repeat==='1' && s.arm===arm && s.mission==='M01'))];
  await Promise.all(probes.map(async slot=>{
    const result=await execute(plan,slot,base,fake,'offline');
    requireOk(result.status==='did_not_pass' && result.requests_seen===4 && !result.regression_detects,
      'Smoke test must reject a no-op '+JSON.stringify(result));
    const evidence=load(join(base,slot.slot_id,'evaluation.json')).regression_v2;
    requireOk(evidence.portable_ids.length===1 && !evidence.mutant_detects &&
      Object.keys(evidence.mutants).length>0, 'Incomplete offline replay');
  }));
  console.log('Rejected no-op in pilot and all three scored setups. '+base);
}

const base=join(process.env.LOCALAPPDATA,'orchestra-2412','opus-half-v2');
const receipt=join(root,'audit','offline-v2.json');
function inspect(){
  return JSON.parse(cmd(python,['-B','study_v2.py','inspect',base]));
}
async function dispatch(plan,slots,codex,lanes){
  let next=0;
  const errors=[];
  async function lane(){
    while(next<slots.length && !errors.length){
      const slot=slots[next++];
      try{
        console.log(new Date().toISOString(),slot.slot_id,'starting');
        const result=await execute(plan,slot,base,openTransport,codex);
        console.log(new Date().toISOString(),slot.slot_id,result.status);
        requireOk(result.status!=='infrastructure_failure','Inspect '+slot.slot_id);
      }catch(err){errors.push(err);}
    }
  }
  await Promise.all(Array.from({length:lanes},()=>lane()));
  if(errors.length)throw new AggregateError(errors,'Dispatch halted for review');
}
async function main(){
  const [action,codex,...other]=process.argv.slice(2);
  requireOk(['--verify','--pilots','--round1'].includes(action) && !other.length,'Invalid action');
  const plan=prepare();
  if(action==='--verify'){
    await offline(plan);
    if(!existsSync(receipt))save(receipt,{block:plan.block});
    requireOk(load(receipt).block===plan.block,'Offline receipt drift');
    console.log('Verified block',plan.block);
    return;
  }
  requireOk(isAbsolute(codex) && cmd(codex,['--version']).trim()===plan.freeze.cli,'Wrong CLI');
  requireOk(load(receipt).block===plan.block,'Revalidate after changes');
  const pilot=action==='--pilots';
  if(pilot){
    mkdirSync(base);
    save(join(base,'protocol.json'),plan.freeze);
  }
  const state=inspect();
  const slots=plan.freeze.rows.filter(r=>r.repeat===(pilot?'0':'1'));
  requireOk(state.stage===(pilot?'pilot':'round1') && state.issues.length===0,'Stage not eligible: '+state.stage);
  requireOk(slots.length===(pilot?3:18) && slots.every(s=>state.remaining.includes(s.slot_id)) &&
    slots.every(s=>!existsSync(join(base,s.slot_id))),'Missing or previously attempted slot');
  await dispatch(plan,slots,codex,pilot?3:6);
  const result=inspect();
  console.log('Stage',result.stage, 'pilots',result.pilot.passes,'scored',result.round1.passes,'of',result.round1.valid);
}

if(process.argv[1] && pathToFileURL(resolve(process.argv[1])).href===import.meta.url){
  main().catch(e=>{console.error(e);process.exitCode=1;});
}
