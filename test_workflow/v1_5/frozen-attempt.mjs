// No default action. Explicit control calibration and live attempts are separate.
import {execFileSync} from 'node:child_process';
import {parseArgs} from 'node:util';
import {join,resolve,relative,isAbsolute,sep} from 'node:path';
import {mkdirSync,readFileSync,writeFileSync,cpSync,readdirSync} from 'node:fs';
import {randomUUID} from 'node:crypto';
import {cpus,totalmem,platform,arch} from 'node:os';
import {pathToFileURL} from 'node:url';
import {openTransport,baseInstructions} from '../runner/transport.mjs';
import {openWorkspace} from '../runner/workspace.mjs';
import {createTelemetry} from '../runner/telemetry.mjs';
import {deliver} from '../runner/team.mjs';
import {root,read,json,write,hash,git,revision,protocol,inputs,fixture,calibrate,
        requireControls,snapshot} from '../runner/evaluator.mjs';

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

export {attempt};
