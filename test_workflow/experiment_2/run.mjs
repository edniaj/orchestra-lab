// Importing this module or running it without an action cannot start a study.
import {spawn,execFileSync} from 'node:child_process';
import {randomUUID} from 'node:crypto';
import {mkdirSync,readFileSync,writeFileSync,existsSync} from 'node:fs';
import {resolve,join,relative,isAbsolute,sep} from 'node:path';
import {pathToFileURL} from 'node:url';
import {parseArgs} from 'node:util';
import {createTelemetry} from '../runner/telemetry.mjs';
import {openTransport} from '../runner/transport.mjs';
import {openWorkspace,hash,root,tree,pin,digest} from './workspace.mjs';
import {assignments,inputs,fingerprints,limits,gate,protectedModules} from './protocol.mjs';
import {deliver} from './team.mjs';

const python=resolve(root,'../../.benchmarks/long-env/Scripts/python.exe');
export const defaultModel='gpt-6.3-astra';
const save=(file,obj)=>writeFileSync(file,JSON.stringify(obj,null,2)+'\n',{flag:'wx',flush:true});
const json=file=>JSON.parse(readFileSync(file,'utf8'));
const requireOk=(ok,reason)=>{if(!ok) throw Error(reason);};
const encoded=pairs=>Object.fromEntries([...pairs].map(([k,b])=>[k,Buffer.from(b).toString('base64')]));
const driver=name=>hash(readFileSync(join(root,name)));

function grade(packet) {
  return new Promise((resolve,reject)=>{
    const proc=spawn(python,['-B',join(root,'judge.py'),'--sandbox'],
      {windowsHide:true,timeout:450000,stdio:['pipe','pipe','pipe']});
    let out='', err='';
    proc.stdout.setEncoding('utf8').on('data',s=>{out+=s;});
    proc.stderr.setEncoding('utf8').on('data',s=>{err+=s;});
    proc.on('error',reject);
    proc.stdin.on('error',reject);
    proc.on('close',code=>{
      if (code!==0) return reject(Error('Check service exited '+code+' '+err.slice(-350)));
      try {resolve(JSON.parse(out));} catch {reject(Error('Invalid result from check service'));}
    });
    proc.stdin.end(JSON.stringify(packet));
  });
}

export async function check(r,project,changes,hidden=false,label='pilotapp',expectedImage){
  const app=new Map([...project].filter(([p])=>p.startsWith('pilotapp/')));
  const immutable=['__init__.py','settings.py','tests.py',...protectedModules[r.mission]];
  for(const {path,after} of changes){
    requireOk(/^pilotapp\/(?:[a-zA-Z0-9_]+\/)*[a-zA-Z0-9_]+\.py$/.test(path) &&
      !immutable.includes(path.slice(9)), 'Invalid or protected module '+path);
    app.set(path,Buffer.from(after));
  }
  const packet={app:encoded(app),label,pin,hidden:hidden?encoded(tree(join(root,'cases',r.mission,'hidden'))):{},
    judge:driver('judge.py'),fixture:driver('../cases/fixture.py'),reporter:driver('../cases/_results.py')};
  const verdict=await grade(packet);
  requireOk((!expectedImage || verdict.image===expectedImage) && verdict.phases.length===(hidden?2:1),
    'Unexpected runtime or missing phase');
  return {...verdict,submission:digest(app)};
}

// Inspect effective inputs before dispatching any request, including helper launches.
export function auditPacket(data,r,input){
  const {prompt,instructions,tools}=data;
  const packet=JSON.stringify({prompt,instructions,tools});
  requireOk(!/scenario\.md|acceptance_suite|\/hidden\/|\/reference\/pilotapp/i.test(packet),'Evaluator material exposed');
  const map=input.overlay.get('AGENTS.md')?.toString('utf8');
  requireOk((r.repo_setup==='guided')===Boolean(map),'Incorrect guidance condition');
  requireOk(map ? instructions.endsWith(map) : !/AGENTS\.md|guides\//i.test(instructions),'Map exposure mismatch');
  if(r.method==='codex') requireOk(!input.research,'Baseline received research directions');
  const shared=map ? instructions.slice(0,-map.length) : instructions;
  requireOk(!shared.includes('pilotapp/') && !JSON.stringify(tools).includes('pilotapp/'),'Shared path hint');
}

export async function controls(mission,out){
  const row={mission,repo_setup:'original',method:'codex'};
  const input=inputs(row), pinned=fingerprints(row);
  const diffs=[...tree(join(root,'cases',mission,'reference'))].map(([path,buf])=>({path,after:buf.toString()}));
  const [starter,reference]=await Promise.all([check(row,input.project,[],true),check(row,input.project,diffs,true)]);
  mkdirSync(out);
  save(join(out,'starter.json'),starter);
  save(join(out,'reference.json'),reference);
  const failed=starter.phases[1].checks.filter(c=>c.check_status==='fail');
  const allPass=phase=>phase.passed && phase.checks.length && phase.checks.every(c=>c.check_status==='pass');
  requireOk(starter.image===reference.image && allPass(starter.phases[0]) && failed.length>0
    && starter.phases[1].checks.every(c=>['pass','fail'].includes(c.check_status))
    && reference.phases.every(allPass),'Starter or reference does not discriminate');
  const printChecks=phase=>phase.checks.map(c=>c.check_id).sort();
  const signatures=Object.fromEntries(assignments().filter(r=>r.mission===mission).map(r=>[r.attempt_id,fingerprints(r)]));
  save(join(out,'controls.json'),{mission,pinned,signatures,image:reference.image,public:printChecks(reference.phases[0]),
    hidden:printChecks(reference.phases[1]),negative:failed.length});
  console.log(mission,'public',starter.phases[0].checks.length,'starter failures',failed.length,
    'reference hidden passed',reference.phases[1].checks.length);
}

export function pressure(events){
  const leads=new Set(events.filter(e=>e.type==='worker_start' && e.role==='lead').map(e=>e.worker_id));
  const fractions=events.filter(e=>e.type==='usage' && leads.has(e.worker_id) && e.input_tokens>0 && e.window_tokens>0)
    .map(e=>e.input_tokens/e.window_tokens);
  const peak=fractions.length?Math.max(...fractions):null;
  const sustained=fractions.filter(v=>v>=gate.minimum_repeated).length;
  const stages=events.filter(e=>e.type==='milestone'||e.type==='submission');
  const distinct=stages.length===4 && stages.every((s,i)=>s.ordinal===i+1 && s.checked && s.changed);
  return {peak,requests:fractions.length,sustained,distinct,
    meets:distinct && peak!==null && peak>=gate.minimum_peak && sustained>=gate.minimum_requests};
}

function preconditions(r,base,receipts,codex,model){
  const pinned=fingerprints(r);
  const control=json(join(receipts,r.mission,'controls.json'));
  requireOk(JSON.stringify(pinned)===JSON.stringify(control.signatures[r.attempt_id]),'Recheck updated fixtures or harness');
  const cli=execFileSync(codex,['--version'],{windowsHide:true,encoding:'utf8'}).trim();
  if(r.cohort==='held_out'){
    for(const c of assignments().filter(row=>row.cohort==='calibration')){
      const dir=join(base,c.attempt_id);
      const meta=json(join(dir,'manifest.json'));
      const events=readFileSync(join(dir,'events.jsonl'),'utf8').trim().split('\n').map(line=>JSON.parse(line));
      const done=json(join(dir,'result.json'));
      requireOk(meta.model===model && meta.cli===cli && meta.image===control.image &&
        JSON.stringify(meta.hashes)===JSON.stringify(fingerprints(c)) && meta.row.attempt_id===c.attempt_id
        && done.requests_seen===4 && ['verified','did_not_pass'].includes(done.status)
        && !done.protocol_deviation && pressure(events).meets,'Plain-Codex pressure gate did not pass for '+c.attempt_id);
    }
  }
  return {control,cli,pinned};
}

async function attempt(r,base,receipts,codex,model){
  const {control,cli,pinned}=preconditions(r,base,receipts,codex,model);
  const data=inputs(r);
  const ws=openWorkspace(data),revision=ws.revision();
  const dir=join(base,r.attempt_id), cwd=join(dir,'empty');
  mkdirSync(dir);mkdirSync(cwd);
  const runId=randomUUID(),trigger=r.compaction==='early_compaction'?18500:null;
  const manifest={runId,row:r,revision,hashes:pinned,image:control.image,model,cli,trigger,
    limits,effort:r.effort,host:process.platform,started:new Date().toISOString()};
  save(join(dir,'manifest.json'),manifest);
  const cancel=new AbortController();
  const stop=reason=>{if(!cancel.signal.aborted)cancel.abort(Error(reason));};
  const telemetry=createTelemetry({dir,runId,row:r,model,trigger,limits,onLimit:stop});
  const timer=setTimeout(()=>stop('wall_limit'),limits.wall_ms);
  const result={status:'infrastructure_failure',owner_interventions:0,one_shot_pass:false};
  const pending=new Set();
  let client,seq=0,issue=false;
  function runChecks(snapshot,label,id){
    const file='visible-'+(++seq)+'.json';
    const work=(async()=>{
      telemetry.event('check_start',{worker_id:id,path:file,revision:snapshot.revision(),label});
      const g=await check(r,data.project,snapshot.changesFromBaseline(),false,label,control.image);
      save(join(dir,file),g);
      const p=g.phases[0];
      telemetry.event('check_end',{worker_id:id,path:file,status:g.passed?'pass':'did_not_pass',
        duration_ms:p.duration_ms,revision:snapshot.revision()});
      return [g.passed?'PASS':'DID NOT PASS',p.stdout.slice(-4000),p.log.slice(-12000)].join('\n');
    })().catch(()=>{stop('visible_check_infrastructure_failure');return 'Check unavailable';});
    pending.add(work);
    work.finally(()=>pending.delete(work));
    return work;
  }
  try {
    client=await openTransport({cwd,codex,model,effort:r.effort,trigger,signal:cancel.signal,
      onIsolation:(id,d)=>telemetry.event('isolation',{worker_id:id,...d}),
      onMeterIssue:(id,reason)=>{issue=true;telemetry.event('meter_issue',{worker_id:id,reason});},
      onUsage:(id,metrics)=>telemetry.usage(id,metrics),onCompaction:id=>telemetry.compaction(id)});
    const transport={async run(packet){
      auditPacket(packet,r,data);
      return client.run(packet);
    }};
    const submission=await deliver({row:r,workspace:ws,...data,telemetry,transport,dir,runChecks,
      signal:cancel.signal});
    await client.close();
    Object.assign(result,submission);
    if(!submission.submitted) result.status='no_submission';
    else{
      telemetry.event('verification_start',{revision:ws.revision()});
      const start=performance.now();
      const grade=await check(r,data.project,ws.diff(),true,'pilotapp',control.image);
      save(join(dir,'evaluation.json'),grade);
      result.verification_ms=Math.round(performance.now()-start);
      const [pub,hidden]=grade.phases.map(p=>p.checks);
      const ids=arr=>arr.map(c=>c.check_id);
      const complete=(actual,expected)=>expected.every(id=>ids(actual).filter(s=>s===id).length===1);
      const regression=pub.some(c=>c.check_status==='pass' && /^pilotapp\.test_\w+\./.test(c.check_id));
      result.regression_added=regression&&submission.regression_added;
      const checks=pub.concat(hidden);
      result.checks_passed=checks.filter(c=>c.check_status==='pass').length;
      result.checks_failed=checks.filter(c=>!['pass','skip'].includes(c.check_status)).length;
      result.checks_skipped=checks.filter(c=>c.check_status==='skip').length;
      result.one_shot_pass=Boolean(grade.passed&&complete(pub,control.public)&&complete(hidden,control.hidden)
        &&submission.architecture_recorded&&result.regression_added);
      result.status=result.one_shot_pass?'verified':'did_not_pass';
      telemetry.event('verification_end',{duration_ms:result.verification_ms,status:result.status});
    }
  }catch(error){
    result.failure=String(error.message).split('\n')[0].slice(0,200);
  }finally{
    await client?.close();
    await Promise.allSettled([...pending]);
    clearTimeout(timer);
  }
  if(cancel.signal.aborted){result.status=cancel.signal.reason.message;result.one_shot_pass=false;}
  if(issue)result.protocol_deviation='incomplete_usage';
  const summary=telemetry.finish(result);
  const events=readFileSync(join(dir,'events.jsonl'),'utf8').trim().split('\n').map(line=>JSON.parse(line));
  const pressureResult=pressure(events);
  save(join(dir,'result.json'),{...result,...summary,pressure:pressureResult});
  console.log(r.attempt_id,result.status,pressureResult);
  if(summary.protocol_deviation||result.status==='infrastructure_failure')process.exitCode=1;
}

async function main(){
  const {values:v}=parseArgs({options:{controls:{type:'string'},live:{type:'string'},out:{type:'string'},model:{type:'string'},
    receipts:{type:'string'},codex:{type:'string'}}});
  requireOk(v.out && Boolean(v.controls)!==Boolean(v.live),'Choose --controls CASE or --live ASSIGNMENT and --out BASE');
  const base=resolve(v.out);
  const rel=relative(resolve(root,'../..'),base);
  requireOk(existsSync(base)&&(isAbsolute(rel)||rel.startsWith('..'+sep)), 'Use an existing output base outside the repo');
  if(v.controls){
    requireOk(Object.hasOwn(protectedModules,v.controls),'Unknown case');
    await controls(v.controls,join(base,v.controls));
  }else{
    const r=assignments().find(r=>r.attempt_id===v.live);
    requireOk(r&&v.receipts&&v.codex,'Specify one listed assignment, --receipts and --codex');
    const model=v.model??defaultModel;
    requireOk(/^[a-zA-Z0-9][a-zA-Z0-9._-]*$/.test(model),'Expected an explicit Codex model identifier');
    const cohort=join(base,'model-'+model);
    mkdirSync(cohort,{recursive:true});
    await attempt(r,cohort,resolve(v.receipts),resolve(v.codex),model);
  }
}
if(process.argv[1]&&pathToFileURL(resolve(process.argv[1])).href===import.meta.url){
  main().catch(err=>{console.error(err.message);process.exitCode=1;});
}
