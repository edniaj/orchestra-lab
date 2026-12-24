// Compare the single confirmation against its own earlier assignment. No inference.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';

const here=import.meta.dirname;
const original=join(here,'../full_stack/results/F01-orchestra'),trial=join(here,'F01-orchestra');
const text=path=>readFileSync(path,'utf8');
const json=(dir,file)=>JSON.parse(text(join(dir,file+'.json')));
const lines=(dir,file)=>text(join(dir,file+'.jsonl')).trim().split('\n').filter(Boolean).map(JSON.parse);
const versions=json(trial,'versions');
const sha=file=>createHash('sha256').update(readFileSync(file)).digest('hex');
const protocol=join(here,'../full_stack/results/protocol.json');
const flags=process.argv.slice(2);
assert.ok(!flags.length||(flags.length===1&&flags[0]==='--snapshot'),'Only --snapshot is supported');
assert.deepEqual(Object.keys(versions.changes).sort(),['../../orchestra/agents.mjs','../../orchestra/skills.mjs']);
assert.equal(versions.protocol,'8b16d83f76879457b67167062b98836ec95edf0591076f42a3e0cee9adede100');
assert.equal(sha(protocol),versions.protocol);
assert.equal(versions.effort,'medium');
assert.equal(versions.compaction,'default');
for(const [name,hash] of Object.entries(JSON.parse(text(protocol)).hashes)){
  const pair=versions.changes[name];
  if(pair)assert.equal(pair.original,hash);
  const file=pair&&flags.includes('--snapshot')?join(here,'snapshot',name.slice(6)+'.txt'):join(here,'../full_stack',name);
  assert.equal(sha(file),pair?.current??hash);
}
assert.equal(sha(join(here,'stock.mjs')),versions.launcher);
const {started:first,...a}=json(original,'assignment'),{started:next,...b}=json(trial,'assignment');
assert.notEqual(first,next);
assert.deepEqual(a,b);
const identities=new Set();
function measure(dir,version){
  const events=lines(dir,'events'),checks=lines(dir,'checks');
  const g=json(dir,'grade'),result=json(dir,'result'),state=json(dir,'state');
  assert.equal(result.revision,b.revision);
  assert.equal(result.request_sha256,b.request_sha256);
  assert.equal(result.submitted,g.submitted);
  assert.equal(g.one_shot_pass,g.public.passed&&g.private.passed&&g.regression_detects&&result.submitted);
  assert.equal(g.faults_total,16);
  assert.equal(Object.values(g.regression_v2.detected_by_fault).filter(x=>x.length).length,g.faults_detected);
  const workers=new Map(),reads=new Map();
  const rows=events.filter(e=>e.kind==='usage');
  let max=0,main=0,input=0,output=0,cached=0;
  for(const e of events){
    assert.notEqual(e.kind,'meter-issue');
    if(e.role)workers.set(e.workerId,{role:e.role,input:0,cached:0,output:0});
    if(e.kind==='isolation'){
      assert.ok(e.thread_id_hash&&!identities.has(e.thread_id_hash));
      identities.add(e.thread_id_hash);
    }
    if(e.tool==='read_file'&&e.path&&!e.failed){
      if(!reads.has(e.path))reads.set(e.path,new Set());
      reads.get(e.path).add(e.workerId);
    }
    if(e.kind!=='usage')continue;
    const w=workers.get(e.worker);
    assert.ok(w);
    w.input+=e.input;w.cached+=e.cached;w.output+=e.output;
    assert.deepEqual([w.input,w.cached,w.output],[e.cumulative_input_tokens,e.cumulative_cached_input_tokens,e.cumulative_output_tokens]);
    assert.equal(e.model,b.model);
    input+=e.input;cached+=e.cached;output+=e.output;
    max=Math.max(max,e.input);
    if(['research','plan','verify'].includes(w.role)) main=Math.max(main,e.input);
  }
  assert.equal(workers.size,events.filter(e=>e.kind==='isolation').length);
  assert.ok([...workers.values()].every(w=>w.input>0));
  if(result.submitted){
    assert.equal(state.phase,'delivered');
    assert.equal(state.review.status,'pass');
    assert.ok(state.results.every(r=>r.code===0&&r.revision===state.revision));
  }
  const count=role=>[...workers.values()].filter(w=>w.role.split('-')[0]===role).length;
  const lists=events.filter(e=>e.tool==='list_skills'&&!e.failed);
  const handoffs=events.filter(e=>e.kind==='handoff');
  return {version,sessions:workers.size,research_helpers:count('researcher'),builders:count('build'),
    repairs:count('fix'),reviewers:count('verify'),usage_records:rows.length,
    lookups:lists.length,lookup_chars:lists.reduce((s,r)=>s+r.chars,0),
    skill_reads:events.filter(e=>e.tool==='read_skill').length,
    handoffs:handoffs.length,passages:handoffs.filter(e=>e.status==='included').length,
    shared_paths:[...reads.values()].filter(s=>s.size>1).length,distinct_paths:reads.size,
    check_invocations:checks.length,public_count:g.public.checks.length,private_count:g.private.checks.length,
    compactions:events.filter(e=>e.kind==='compaction').length,main_peak:main,max_peak:max,
    input,cached,uncached:input-cached,output,total:input+output,
    estimated_standard_credits:Number(((input-cached)*0.0002+cached*0.00001+output*0.001).toFixed(2)),
    seconds_to_submit:Math.round(result.elapsed_ms/1000),
    faults_caught:g.faults_detected,faults_possible:g.faults_total,pass:g.one_shot_pass};
}
const rows=[measure(original,'original'),measure(trial,'candidate')];
const fields=Object.keys(rows[0]);
writeFileSync(join(here,'comparison.csv'),[fields.join(','),...rows.map(r=>fields.map(k=>r[k]).join(','))].join('\n')+'\n');
console.table(fields.slice(1).map(metric=>({metric,original:rows[0][metric],candidate:rows[1][metric]})));
