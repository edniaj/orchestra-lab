// No default action. Explicit control calibration and live attempts are separate.
import {execFileSync} from 'node:child_process';
import {parseArgs} from 'node:util';
import {join,resolve,relative,isAbsolute,sep} from 'node:path';
import {mkdirSync,readFileSync,writeFileSync,cpSync,readdirSync} from 'node:fs';
import {randomUUID} from 'node:crypto';
import {cpus,totalmem,platform,arch} from 'node:os';
import {pathToFileURL} from 'node:url';
import {openTransport,baseInstructions} from './transport.mjs';
import {openWorkspace} from './workspace.mjs';
import {createTelemetry} from './telemetry.mjs';
import {deliver} from './team.mjs';
import {root,read,json,write,hash,git,revision,protocol,inputs,fixture,calibrate,
        requireControls,snapshot} from './evaluator.mjs';

const limits={input:1500000,output:40000,wall_ms:30*60*1000,concurrent_helpers:3};
const version=cmd=>execFileSync(cmd,['--version'],{windowsHide:true,timeout:15000,encoding:'utf8'}).trim();
const csv=value=>'"'+String(value??'').replaceAll('"','""')+'"';

function gitFiles(folder){
  const app=join(folder,'pilotapp');
  const files=readdirSync(app,{recursive:true,withFileTypes:true}).filter(f=>f.isFile());
  return hash(files.map(f=>{
    const path=join(f.parentPath,f.name);
    return relative(app,path).split(sep).join('/')+' '+hash(readFileSync(path));
  }).sort().join('\n'));
}

async function attempt(row,options,hashes){
  const {out,model,effort,image,python,codex}=options;
  const runId=randomUUID();
  const dir=join(out,runId);
  mkdirSync(dir);
  const trigger=row.compaction==='early_compaction'?18500:null;
  const checkout=join(dir,'project');
  const cwd=join(dir,'empty');
  mkdirSync(cwd);
  const assigned=inputs(row);
  const abort=new AbortController();
  const stop=reason=>{if(!abort.signal.aborted) abort.abort(new Error(reason));};
  const interrupt=()=>stop('interrupted');
  process.on('SIGINT',interrupt);
  process.on('SIGTERM',interrupt);
  const recording={dir,runId,row,model,trigger,limits,onLimit:stop};
  const manifest={run_id:runId,row,hashes,model,effort,trigger,limits,image,
    baseInstructions,node:process.version,platform:platform(),arch:arch(),cpu:cpus()[0]?.model,
    host_memory_bytes:totalmem(),setup_started:new Date().toISOString(),
    inputs:Object.fromEntries(Object.entries(assigned).map(([k,v])=>[k,hash(v)]))};
  write(join(dir,'launch.json'),manifest);
  const result={status:'infrastructure_failure',owner_interventions:0,one_shot_pass:false};
  const checks=[];
  const pending=new Set();
  let timer, telemetry, transport, sequence=0, phase='setup', lostUsage=false;
  const recordChecks=(summary,path,gate,rev)=>{
    for(const c of summary.checks){
      checks.push({run_id:runId,check_id:c.check_id,stage:'verification',revision:rev,
        phase:summary.phase,gate,critical:gate==='final',check_status:c.check_status,
        duration_ms:c.duration_ms,evidence_path:path+'/'+summary.log});
    }
  };
  function runChecks(ws,label,id){
    const work=(async()=>{
      const name='visible-'+(++sequence);
      const checkDir=join(dir,name);
      const candidate=join(dir,name+'-app');
      snapshot(ws,checkout,candidate);
      const state=gitFiles(candidate);
      telemetry.event('check_start',{worker_id:id,label,path:name,revision:state});
      await fixture(python,['visible',row.mission,'--candidate',candidate,'--checkout',checkout,
        '--image',image,'--label',label,'--out',checkDir]);
      const report=json(join(checkDir,'result.json'));
      if(report.exit===125||report.exit===126||report.exit===127) throw Error('Container unavailable');
      recordChecks(report,name,'development',state);
      telemetry.event('check_end',{worker_id:id,label,path:name,status:report.passed?'pass':'did_not_pass',
        duration_ms:report.duration_ms,revision:state});
      const log=read(join(checkDir,report.log));
      const output=read(join(checkDir,report.stdout)).split(/\r?\n/).filter(line=>!line.startsWith('CASE_RECORD ')).join('\n');
      return [report.passed?'PASS':'DID NOT PASS',output.slice(-2500),log.slice(-10000)].join('\n');
    })().catch(()=>{
      stop('visible_check_infrastructure_failure');
      return 'The local test environment failed.';
    });
    pending.add(work);
    work.finally(()=>pending.delete(work));
    return work;
  }
  try{
    manifest.cli=version(codex);
    manifest.python=version(python);
    await fixture(python,['prepare',row.mission,'--setup',row.repo_setup,'--out',checkout]);
    const head=git(checkout,'rev-parse','HEAD');
    if(git(checkout,'rev-parse','HEAD^')!==revision) throw Error('Pin mismatch');
    const ws=openWorkspace({checkout,mission:row.mission});
    manifest.checkout=head;
    manifest.app_hash=gitFiles(checkout);
    manifest.guidance_loaded=Boolean(ws.get('AGENTS.md'));
    if(manifest.guidance_loaded!==(row.repo_setup==='guided')) throw Error('Guidance mismatch');
    manifest.setup_completed=new Date().toISOString();
    phase='initialization';
    const initTimeout=setTimeout(()=>stop('initialization_timeout'),60000);
    try{
      transport=await openTransport({cwd,model,effort,trigger,codex,signal:abort.signal,
        onIsolation:(id,data)=>telemetry.event('isolation',{worker_id:id,...data}),
        onMeterIssue:(id,reason)=>{lostUsage=true;telemetry.event('meter_issue',{worker_id:id,reason});},
        onUsage:(id,data)=>{
          if(data.input_tokens==null||data.output_tokens==null) lostUsage=true;
          telemetry.usage(id,data);
        }, onCompaction:id=>telemetry.compaction(id)});
    } finally {clearTimeout(initTimeout);}
    phase='delivery';
    telemetry=createTelemetry(recording);
    timer=setTimeout(()=>stop('wall_limit'),limits.wall_ms);
    const submission=await deliver({row,...assigned,workspace:ws,transport,telemetry,dir,runChecks,
      signal:abort.signal,revision:head});
    const {submitted,...fields}=submission;
    Object.assign(result,fields);
    await transport.close();
    if(!submitted){
      result.status='no_submission';
    } else {
      phase='verification';
      const began=performance.now();
      const target=join(dir,'submission');
      snapshot(ws,checkout,target);
      const rev=gitFiles(target);
      const gradeDir=join(dir,'evaluation');
      telemetry.event('verification_start',{revision:rev});
      await fixture(python,['grade',row.mission,'--kind','submission','--candidate',target,
        '--out',gradeDir,'--image',image]);
      const evaluation=json(join(gradeDir,'result.json'));
      if(evaluation.image!==image||evaluation.pin!==revision||evaluation.mission!==row.mission)
        throw Error('Evaluation drift');
      for(const stage of evaluation.phases) recordChecks(stage,'evaluation','final',rev);
      const final=checks.filter(c=>c.gate==='final');
      result.verification_ms=Math.round(performance.now()-began);
      result.checks_passed=final.filter(c=>c.check_status==='pass').length;
      result.checks_skipped=final.filter(c=>c.check_status==='skip').length;
      result.checks_failed=final.length-result.checks_passed-result.checks_skipped;
      if(evaluation.phases.some(p=>[125,126,127].includes(p.exit))) throw Error('Container unavailable');
      const regressionRan=final.some(c=>c.check_id.startsWith('pilotapp.test_') && c.check_status==='pass');
      result.regression_added=Boolean(fields.regression_added && regressionRan);
      const good=evaluation.status==='pass' && evaluation.phases.some(p=>p.phase==='hidden') &&
        evaluation.phases.some(p=>p.phase==='public') && final.length && fields.architecture_recorded && result.regression_added;
      result.status=good?'verified':'did_not_pass';
      result.one_shot_pass=Boolean(good);
      telemetry.event('verification_end',{status:result.status,duration_ms:result.verification_ms});
    }
  } catch(error) {
    manifest.failure_phase=phase;
    manifest.error_type=error.name;
    // Keep setup failures visible without recording CLI stderr or user credentials.
    manifest.failure=String(error.message).split('\n')[0].slice(0,180);
  } finally {
    clearTimeout(timer);
    if(transport) await transport.close();
    await Promise.allSettled([...pending]);
    process.off('SIGINT',interrupt);
    process.off('SIGTERM',interrupt);
  }
  if(abort.signal.aborted){
    result.status=abort.signal.reason.message;
    result.one_shot_pass=false;
  }
  if(!telemetry) {
    // An attempt that never reached the ticket has no observed delivery duration.
    telemetry=createTelemetry(recording);
    result.never_started=true;
  }
  if(lostUsage) result.protocol_deviation='incomplete_usage';
  manifest.outcome=result.status;
  manifest.lost_usage_fields=lostUsage;
  const header=read(join(root,'data','checks.csv')).trim();
  const cols=header.split(',');
  writeFileSync(join(dir,'checks.csv'),[header,...checks.map(c=>cols.map(k=>csv(c[k])).join(',')),''].join('\r\n'),{flag:'wx'});
  cpSync(join(root,'data','facts.csv'),join(dir,'facts.csv'));
  const line=telemetry.finish(result);
  manifest.lost_usage_fields ||= line.protocol_deviation==='incomplete_usage';
  write(join(dir,'manifest.json'),manifest);
  write(join(dir,'summary.json'),line);
  return line;
}

function comparisons(out,rows) {
  const metrics=['one_shot_pass','main_peak_input_tokens','helper_peak_input_tokens','main_input_tokens',
    'helper_input_tokens','team_input_tokens','team_output_tokens','cached_input_tokens','main_compactions',
    'team_compactions','repeat_lines','lead_scout_overlap_lines','submission_ms','verification_ms','wall_ms'];
  const index=new Map(rows.map(row=>[row.attempt_id,row]));
  const lines=[['run_id','attempt_id','mission','compaction','comparison','control_id','control_run_id',
    'metric','observed','control','difference'].join(',')];
  const eligible=r=>r && !r.protocol_deviation && ['verified','did_not_pass','no_submission',
    'input_token_limit','output_token_limit','wall_limit'].includes(r.status);
  for(const row of rows){
    if(!eligible(row)) continue;
    const pairs=[['unguided',row.baseline_id]];
    if(row.repo_setup==='guided') pairs.push(['guided',row.same_setup_codex_id]);
    for(const [label,id] of pairs){
      const control=index.get(id);
      if(row.attempt_id===id || !eligible(control)) continue;
      for(const key of metrics){
        if(row[key]===''||control[key]==='') continue;
        const delta=Number(row[key])-Number(control[key]);
        lines.push([row.run_id,row.attempt_id,row.mission,row.compaction,label,id,control.run_id,key,
          row[key],control[key],delta].map(csv).join(','));
      }
    }
  }
  writeFileSync(join(out,'comparisons.csv'),lines.join('\r\n')+'\r\n',{flush:true});
}

function summarize(out,rows) {
  const header=read(join(root,'data','raw_results.csv')).trim();
  const cols=header.split(',');
  const lines=rows.map(row=>cols.map(k=>csv(row[k])).join(','));
  writeFileSync(join(out,'raw_results.csv'),[header,...lines,''].join('\r\n'),{flush:true});
}

async function main(){
  const string={type:'string'},flag={type:'boolean'};
  const {values:opts}=parseArgs({options:{
    calibrate:flag,live:flag,attempt:string,out:string,controls:string,
    image:string,model:string,effort:string,python:string,codex:string
  }});
  if(opts.image==='macos-native'){
    opts.image=execFileSync(opts.python||'python',['-B','-c','from fixture import native_image; print(native_image())'],{
      cwd:join(root,'cases'),encoding:'utf8',windowsHide:true
    }).trim();
  }
  if(Boolean(opts.live)===Boolean(opts.calibrate)||!opts.out||!/^(?:sha256|macos):[a-f0-9]{64}$/.test(opts.image??''))
    throw Error('Select one explicit action, an unused --out directory and --image macos-native or a local image ID.');
  const out=resolve(opts.out);
  const rel=relative(resolve(root,'..'),out);
  if(!isAbsolute(rel)&&rel!=='..'&&!rel.startsWith('..'+sep)) throw Error('Evidence must be outside the project');
  const options={...opts,out,python:opts.python||'python',codex:opts.codex||'codex'};
  const table=protocol();
  if(opts.calibrate){
    if(opts.attempt) throw Error('Calibration has no scored attempts');
    mkdirSync(out);
    return calibrate({...options,missions:[...new Set(table.map(r=>r.mission))]});
  }
  if(!opts.controls||!opts.model||!['low','medium','high','xhigh'].includes(opts.effort))
    throw Error('Select reviewed controls, model and effort explicitly');
  const rows=table.filter(r=>r.attempt_id===opts.attempt||
    (opts.attempt==='pilot'&&r.mission==='M4')||(opts.attempt==='remaining'&&r.mission!=='M4'));
  if(!rows.length) throw Error('Select pilot, remaining or an exact attempt ID');
  const calibrated=new Map([...new Set(rows.map(r=>r.mission))].map(mission=>
    [mission,requireControls(resolve(opts.controls),mission,opts.image)]));
  mkdirSync(out);
  const results=[];
  for(const row of rows){
    const line=await attempt(row,options,calibrated.get(row.mission));
    results.push(line);
    summarize(out,results);
    comparisons(out,results);
    console.log(row.attempt_id,line.status,line.run_id);
    if(!['verified','did_not_pass','no_submission','input_token_limit','output_token_limit','wall_limit'].includes(line.status)
       ||line.protocol_deviation) {
      process.exitCode=1;
      break;
    }
  }
}

if(process.argv[1] && pathToFileURL(process.argv[1]).href===import.meta.url){
  main().catch(error=>{console.error(error.message);process.exitCode=1;});
}
