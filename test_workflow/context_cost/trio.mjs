// Read-only projection of the selected comparison. No runner, model or grader imports.
// node test_workflow/context_cost/trio.mjs writes only the four derived CSVs in rerun/.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {existsSync,mkdirSync,readFileSync,renameSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import {auditEvents} from './cache_audit.mjs';

const archive=join(import.meta.dirname,'../full_stack/results'), rerun=join(import.meta.dirname,'rerun');
const trial=join(import.meta.dirname,'F01-orchestra');
const read=(dir,name)=>readFileSync(join(dir,name),'utf8');
const json=(dir,name)=>JSON.parse(read(dir,name+'.json'));
const sha=s=>createHash('sha256').update(s).digest('hex');
const missions=['F04','F01','F03'], arms=['codex','pstack','orchestra_original','orchestra_rerun'];
const sums=['credited_faults','faults_total','lead_input','helper_input','team_input','cached_input',
  'uncached_input','team_output','team_tokens','helpers','compactions','elapsed_ms','verification_ms'];
const peaks=['lead_peak','max_peak'];
const sum=values=>values.every(Number.isFinite)?values.reduce((a,b)=>a+b,0):null;
const round=x=>Number(x.toFixed(2));
// Same historical Standard equivalents as cost_gap.mjs. Only Codex has this rate.
const credits=r=>r.arm==='pstack'||r.team_tokens==null?null:
  round((200*r.uncached_input+10*r.cached_input+1000*r.team_output)/1e6);

// Both pinned CSVs have single-line, comma-free fields.
function table(name,hash) {
  const bytes=read(archive,name+'.csv');
  assert.equal(sha(bytes),hash,'Unexpected original '+name);
  const [head,...lines]=bytes.trimEnd().split(/\r?\n/), keys=head.split(',');
  return lines.map(line=>{
    const cells=line.split(',');
    assert.equal(cells.length,keys.length);
    return Object.fromEntries(keys.map((k,i)=>[k,cells[i]]));
  });
}
const scores=table('scorecard','9b439593739712679373a28166e316dff7c0fc9fb58981f24ffd2b3bc57946fe');
const faults=table('faults','0627cdf689c9b057bbc28eae7f7fd6f63c7799523ae02f74692a5976379ab71e');
const protocol=read(archive,'protocol.json');
assert.equal(sha(protocol),'8b16d83f76879457b67167062b98836ec95edf0591076f42a3e0cee9adede100');

function original(mission,arm) {
  const r=scores.find(s=>s.mission===mission&&s.arm===arm);
  const {title,model,outcome,worker_usage,warnings}=r;
  const row={mission,title,arm:arm==='orchestra'?'orchestra_original':arm,model,outcome,
    graded:true,one_shot_pass:r.one_shot_pass==='true',faults_detected:+r.faults_detected};
  for(const k of [...sums,...peaks,'lead_capacity','max_capacity','verified_ms'])
    row[k]=r[k]===''?null:Number(r[k]);
  return {...row,worker_usage,warnings,estimated_standard_credits:credits(row)};
}

function meter(dir,assignment,sessions) {
  const events=read(dir,'events.jsonl').trimEnd().split(/\r?\n/).map(JSON.parse);
  assert.equal(events[0].revision,assignment.revision,'Trace revision');
  const trace=events.filter(e=>!['handoff','read_batch','compaction','cleanup-failed','failure'].includes(e.kind));
  const {totals,workers}=auditEvents(trace,assignment.model,sessions);
  const all=[...workers.values()], main=all.filter(w=>['lead','research','plan','verify'].includes(w.role));
  assert.ok(main.length);
  const peak=rows=>Math.max(...rows.map(w=>w.peak_input));
  const {lead_input,helper_input,team_input,cached_input,uncached_input,team_output,team_tokens}=totals;
  return {lead_input,helper_input,team_input,cached_input,uncached_input,team_output,team_tokens,
    lead_peak:peak(main),max_peak:peak(all),lead_capacity:258400,max_capacity:258400,
    helpers:all.length-main.length,compactions:events.filter(e=>e.kind==='compaction').length,
    worker_usage:'measured'};
}

function candidate(root,mission,hits,sessions) {
  const slot=mission+'-orchestra', dir=join(root,slot), old=join(archive,slot);
  const get=name=>existsSync(join(dir,name+'.json'))?json(dir,name):null;
  // Newest first so an atomic write during a read cannot orphan its predecessors.
  const g=get('grade'), r=get('result'), a=get('assignment');
  const {started,...brief}=json(old,'assignment');
  const row={mission,title:brief.title,arm:'orchestra_rerun',model:brief.model,
    outcome:'pending',graded:false,one_shot_pass:null,warnings:''};
  assert.ok((!g||r)&&(!r||a),slot+' orphaned record');
  if(!a)return existsSync(dir)?{...row,outcome:'claimed'}:row;
  const pkg=JSON.parse(protocol).packages.find(p=>p.id===mission);
  assert.deepEqual(a,{...brief,started:a.started},slot+' assignment');
  assert.deepEqual([a.id,a.arm,a.model,a.limits,a.revision,a.request_sha256,sha(a.prompt)],
    [mission,'orchestra',pkg.model,pkg.limits,pkg.revision,pkg.request,pkg.request],slot+' protocol');
  assert.ok(Date.parse(a.started)>Date.parse(started)&&
    (mission!=='F01'||Date.parse(a.started)>Date.parse(json(trial,'assignment').started)),slot+' reused attempt');
  if(!r){
    // A transport failure can leave the claimed slot with only a terminal event.
    // Ignore the last line until the writer has finished appending it.
    const events=existsSync(join(dir,'events.jsonl'))?read(dir,'events.jsonl').split('\n').slice(0,-1):[];
    const failed=events.some(line=>line.trim()&&JSON.parse(line).kind==='failure');
    return failed?{...row,outcome:'interrupted',warnings:'Failure event without a result'}:{...row,outcome:'started'};
  }
  for(const [key,value] of Object.entries(a))
    if(key!=='prompt'||key in r)assert.deepEqual(r[key],value,slot+' result '+key);
  assert.ok(Number.isSafeInteger(r.elapsed_ms)&&r.elapsed_ms>=0);
  assert.equal(r.submitted,r.status==='delivered');
  row.elapsed_ms=r.elapsed_ms;
  if(r.cause==='infrastructure')return {...row,outcome:'infrastructure',warnings:'Excluded from performance scores'};
  if(r.submitted){
    const state=get('state');
    if(!state)return {...row,outcome:'incomplete',warnings:'Missing delivery state'};
    assert.deepEqual([state.base,state.brief.request,state.brief.effort,state.phase,state.review.status],
      [a.revision,a.prompt,'medium','delivered','pass'],slot+' delivery');
    assert.ok(state.results.length&&state.results.every(t=>t.code===0&&t.revision===state.revision));
  } else row.one_shot_pass=false;
  try {
    Object.assign(row,meter(dir,a,sessions));
    row.estimated_standard_credits=credits(row);
  } catch(error) {
    // Preserve the grade but never turn missing or inconsistent usage into zeros.
    row.warnings='Incomplete telemetry: '+error.message.split('\n')[0];
  }
  if(!g)return {...row,outcome:r.submitted?'awaiting grade':'failed'};
  const v=g.regression_v2, detected=v.detected_by_fault;
  const tests=Object.fromEntries(r.changes.filter(c=>c.before===null&&/^exchange\/test_\w+\.py$/.test(c.path))
    .map(c=>[c.path,c.after]));
  assert.equal(v.test_fingerprint,sha(JSON.stringify(tests,Object.keys(tests).sort())),slot+' graded tests');
  assert.equal(v.fingerprint,json(old,'grade').regression_v2.fingerprint,slot+' fixture');
  assert.deepEqual([v.mission,g.submitted,g.faults_total],[mission,r.submitted,hits.length]);
  assert.deepEqual(Object.keys(detected).sort(),Object.keys(tests).length?hits.map(h=>h.fault).sort():[]);
  assert.equal(g.faults_detected,Object.values(detected).filter(ids=>ids.length).length);
  assert.equal(g.one_shot_pass,r.submitted&&g.public.passed&&g.private.passed&&g.regression_detects);
  assert.ok(Number.isSafeInteger(g.verification_ms)&&g.verification_ms>=0);
  for(const h of hits)h.orchestra_rerun=Number(r.submitted&&Boolean(detected[h.fault]?.length));
  return {...row,outcome:!r.submitted?'failed':g.one_shot_pass?'pass':'fail',graded:true,
    one_shot_pass:g.one_shot_pass,faults_detected:g.faults_detected,faults_total:g.faults_total,
    credited_faults:r.submitted?g.faults_detected:0,verification_ms:g.verification_ms,
    verified_ms:g.one_shot_pass?r.elapsed_ms+g.verification_ms:null};
}

function aggregate(arm,rows) {
  const group=rows.filter(r=>r.arm===arm), passed=group.filter(r=>r.one_shot_pass);
  const graded=group.filter(r=>r.graded).length;
  const row={arm,model:group[0].model,planned:group.length,graded,passes:passed.length,
    failed:group.filter(r=>r.one_shot_pass===false).length,
    unresolved:group.filter(r=>r.one_shot_pass===null).length,
    usage_complete:group.every(r=>r.team_tokens!=null),
    worker_usage:group.every(r=>r.worker_usage)?group[0].worker_usage:null};
  // Never compare one or two completed reruns with three archived attempts.
  for(const k of sums)row[k]=graded===group.length?sum(group.map(r=>r[k])):null;
  for(const k of peaks){
    const total=graded===group.length?sum(group.map(r=>r[k])):null;
    row['mean_'+k]=total==null?null:round(total/group.length);
    row[k]=total==null?null:Math.max(...group.map(r=>r[k]));
  }
  row.mean_verified_ms=passed.length&&graded===group.length?round(sum(passed.map(r=>r.verified_ms))/passed.length):null;
  return {...row,estimated_standard_credits:credits(row)};
}

function differences(mission,rows) {
  const [codex,pstack,old,next]=rows;
  return [[old,codex],[old,pstack],[next,codex],[next,pstack],[next,old]].map(([a,b])=>{
    const delta={mission,arm:a.arm,baseline:b.arm};
    const passes=r=>mission==='ALL'?r.graded===r.planned?r.passes:null:r.one_shot_pass;
    delta.pass_delta=passes(a)==null?null:Number(passes(a))-Number(passes(b));
    for(const k of [...sums,...peaks,'estimated_standard_credits'])
      delta[k+'_delta']=a[k]==null||b[k]==null?null:round(a[k]-b[k]);
    delta.team_tokens_delta_pct=a.team_tokens==null?null:round(100*delta.team_tokens_delta/b.team_tokens);
    return delta;
  });
}

export function report(root=rerun) {
  const rows=[],changes=[],details=[],sessions=new Set();
  for(const mission of missions){
    const hits=faults.filter(h=>h.mission===mission).map(({mission,fault,target,codex,pstack,orchestra})=>
      ({mission,fault,target,codex,pstack,orchestra_original:orchestra,orchestra_rerun:null}));
    const group=['codex','pstack','orchestra'].map(arm=>original(mission,arm));
    for(const r of group)assert.equal(sum(hits.map(h=>+h[r.arm])),r.credited_faults);
    group.push(candidate(root,mission,hits,sessions));
    rows.push(...group);
    changes.push(...differences(mission,group));
    details.push(...hits);
  }
  const totals=arms.map(arm=>aggregate(arm,rows));
  changes.push(...differences('ALL',totals));
  return {scorecard:rows,by_arm:totals,deltas:changes,faults:details};
}

export function writeReport(root=rerun) {
  const data=report(root);
  mkdirSync(root,{recursive:true});
  for(const [name,rows] of Object.entries(data)){
    const file=join(root,name+'.csv'), tmp=file+'.'+process.pid+'.tmp', keys=Object.keys(rows[0]);
    const cell=value=>/[",\r\n]/.test(value)?'"'+String(value).replaceAll('"','""')+'"':value??'';
    writeFileSync(tmp,[keys,...rows.map(r=>keys.map(k=>cell(r[k])))].map(line=>line.join(',')).join('\n')+'\n');
    renameSync(tmp,file);
  }
  return data;
}

if(import.meta.main){
  assert.equal(process.argv.length,2,'No arguments expected');
  const data=writeReport();
  console.table(data.by_arm);
  console.table(data.scorecard.filter(r=>r.arm==='orchestra_rerun'));
}
