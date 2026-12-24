import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdirSync,mkdtempDisposableSync,readFileSync,readdirSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {Script} from 'node:vm';
import {exportResults} from './export.mjs';

const temp = () => mkdtempDisposableSync(join(tmpdir(),'full-stack-export-'));
const text = (dir,path) => readFileSync(join(dir,path),'utf8');
const usage = (worker,input,output=1,cached=0,window=1000) =>
  ({kind:'usage',worker,input,cached,output,window});
const grade = (pass=true,hits=8) => ({
  one_shot_pass:pass,public:{passed:true},private:{passed:pass},regression_added:true,regression_detects:true,
  checks_passed:pass?12:11,checks_failed:pass?0:1,faults_detected:hits,faults_total:10,verification_ms:100,
});
function add(dir,slot,{events=[usage('lead',10)],result={},graded=grade()}={}) {
  const folder = join(dir,slot);
  mkdirSync(folder);
  const [id,arm] = slot.split('-');
  const meta = {id,arm,model:arm==='pstack'?'opus':'codex'};
  const put = (name,data) => writeFileSync(join(folder,name),JSON.stringify(data));
  put('assignment.json',meta);
  if (events) writeFileSync(join(folder,'events.jsonl'),events.map(e=>JSON.stringify(e)+'\n').join(''));
  if (result) put('result.json',{...meta,elapsed_ms:200,status:'submitted',submitted:true,report:'private report',changes:[],...result});
  if (graded) put('grade.json',graded);
}
const row = (exported,slot) => exported.rows.find(r=>r.slot===slot);
test('transport failures receive no performance score and exclude the matched mission',()=>{
  using dir=temp();
  add(dir.path,'F01-codex',{result:{status:'failed',submitted:false,cause:'infrastructure'}});
  add(dir.path,'F01-orchestra');
  add(dir.path,'F01-pstack');
  const result=exportResults(dir.path);
  const outage=row(result,'F01-codex');
  assert.equal(outage.one_shot_pass,null);
  assert.equal(outage.outcome,'infrastructure');
  assert.equal(outage.graded,false);
  assert.ok(result.arms.every(a=>a.rank===null));
});
const arm = (exported,key) => exported.arms.find(r=>r.arm===key);

test('empty plan preserves 18 pending slots and blank metrics without creating attempts', () => {
  using dir = temp();
  const data = exportResults(dir.path);
  assert.deepEqual(readdirSync(dir.path).sort(),['by_arm.csv','index.html','scorecard.csv','usage.csv']);
  assert.equal(data.rows.length,18);
  assert.ok(data.rows.every(r=>r.outcome==='pending' && r.one_shot_pass===null && r.team_input===null));
  assert.ok(data.arms.every(r=>r.rank===null && r.started===0 && r.mean_lead_peak===null));
  assert.equal(text(dir.path,'scorecard.csv').trim().split('\n').length,19);
  assert.equal(text(dir.path,'usage.csv').trim().split('\n').length,1);
  const html = text(dir.path,'index.html');
  assert.match(html,/18 pending launch/);
  assert.doesNotMatch(html.split('<script>')[0],/NaN|Infinity|undefined/);
  new Script(html.match(/<script>([\s\S]+)<\/script>/)[1]);
});

test('assignment, pending grade, failed delivery and graded failure remain distinct', () => {
  using dir = temp();
  add(dir.path,'F01-codex',{result:null,graded:null});
  add(dir.path,'F02-codex',{graded:null});
  add(dir.path,'F03-codex',{result:{status:'stopped',submitted:false}});
  add(dir.path,'F04-codex',{graded:grade(false)});
  const data = exportResults(dir.path);
  assert.deepEqual(data.rows.filter(r=>r.started).map(r=>r.outcome),['started','awaiting grade','failed','fail']);
  const stopped = row(data,'F03-codex');
  assert.equal(stopped.one_shot_pass,false);
  assert.equal(stopped.grader_pass,true);
  assert.equal(stopped.faults_detected,8);
  assert.equal(stopped.credited_faults,0);
  assert.equal(stopped.verified_ms,null);
  assert.equal(arm(data,'codex').failed,2);
  assert.equal(arm(data,'codex').team_input,null);
});

test('request peaks retain capacity and distinguish the main Orchestra roles from all helpers', () => {
  using dir = temp();
  add(dir.path,'F01-codex',{events:[usage('lead',100,20,90),usage('lead',120,4,110)]});
  add(dir.path,'F01-orchestra',{events:[
    usage('research-1',105),usage('researcher-2',300),usage('plan-3',110),usage('build-ui-4',450,2,390,900),
    usage('verify-5',135,15,80,270),usage('fix-ui-6',230),{kind:'compaction',worker:'fix-ui-6'},
    usage('verify-7',102),usage('verify-7',0,0),
  ]});
  const data = exportResults(dir.path), r = row(data,'F01-orchestra');
  assert.deepEqual([r.lead_peak,r.lead_capacity,r.lead_fraction],[135,270,0.5]);
  assert.deepEqual([r.max_peak,r.max_capacity,r.max_fraction],[450,900,0.5]);
  assert.deepEqual([r.lead_input,r.helper_input,r.cached_input,r.team_output],[452,980,470,22]);
  assert.deepEqual([r.team_input,r.uncached_input,r.team_tokens],[1432,962,1454]);
  assert.deepEqual([r.compactions,r.helpers,r.verified_ms],[1,3,300]);
  assert.equal(r.lead_peak_delta,15);
  assert.equal(r.team_tokens_delta,1454-244);
  assert.equal(row(data,'F01-codex').helper_input,0);
  assert.equal(data.usage.filter(e=>e.kind==='compaction').length,1);
});

test('native totals include cache writes and reads exactly once, independent of approximate events', () => {
  using dir = temp();
  const modelUsage = {opus:{inputTokens:25,cacheReadInputTokens:70,cacheCreationInputTokens:5,outputTokens:19,contextWindow:200}};
  const events = [
    {kind:'usage',worker:'lead',input:40,cached:21,output:5,model:'opus'},
    {kind:'usage',worker:'agent-2',input:56,cached:48,output:10,model:'opus'},
    {kind:'result',usage:{input_tokens:25,cache_read_input_tokens:70,cache_creation_input_tokens:5,output_tokens:19},modelUsage},
  ];
  add(dir.path,'F01-pstack',{events,result:{playbook:true}});
  add(dir.path,'F02-pstack',{events:[{kind:'result',modelUsage}]});
  add(dir.path,'F03-pstack',{events:events.slice(0,-1)});
  const data = exportResults(dir.path), r = row(data,'F01-pstack');
  assert.equal(r.playbook,true);
  assert.equal(r.worker_usage,'approximate');
  assert.deepEqual([r.team_input,r.team_output,r.cached_input,r.uncached_input,r.team_tokens],[100,19,70,30,119]);
  assert.deepEqual([r.lead_input,r.helper_input,r.max_peak,r.max_capacity],[40,56,56,200]);
  assert.match(r.warnings,/differs/);
  assert.equal(row(data,'F02-pstack').team_input,100);
  assert.equal(row(data,'F02-pstack').lead_peak,null);
  assert.equal(row(data,'F03-pstack').team_tokens,null);
  assert.match(row(data,'F03-pstack').warnings,/Missing native/);
});

test('only matched missions rank, passes precede faults and time cannot break ties', () => {
  using dir = temp();
  add(dir.path,'F01-codex',{graded:grade(true,5)});
  add(dir.path,'F01-orchestra',{graded:grade(true,5),result:{elapsed_ms:1}});
  add(dir.path,'F01-pstack',{graded:grade(false,10)});
  add(dir.path,'F02-codex',{graded:grade(true,9)});
  let data = exportResults(dir.path);
  assert.deepEqual(data.arms.map(r=>r.rank),[1,1,3]);
  assert.equal(arm(data,'codex').matched,1);
  assert.equal(arm(data,'codex').passes,2);
  add(dir.path,'F02-orchestra',{graded:grade(true,10),result:{elapsed_ms:100000}});
  add(dir.path,'F02-pstack',{graded:grade(true,10)});
  data = exportResults(dir.path);
  assert.deepEqual(data.arms.map(r=>r.arm),['orchestra','codex','pstack']);
  assert.equal(arm(data,'orchestra').matched_fault_delta,1);
  assert.equal(arm(data,'pstack').matched_pass_delta,-1);
});

test('partial or mismatched records flag missingness, never reveal reports or rewrite originals', () => {
  using dir = temp();
  add(dir.path,'F01-codex',{events:[usage('lead',15),{kind:'meter-issue'}]});
  add(dir.path,'F02-codex',{events:[usage('lead',15)],result:{model:'x",<svg>',arm:'orchestra'}});
  add(dir.path,'F03-codex',{events:null});
  const file = 'F03-codex/events.jsonl';
  writeFileSync(join(dir.path,file),'{"kind":');
  const data = exportResults(dir.path);
  assert.equal(row(data,'F01-codex').lead_peak,null);
  assert.equal(row(data,'F02-codex').outcome,'invalid');
  assert.equal(row(data,'F02-codex').one_shot_pass,null);
  assert.equal(row(data,'F03-codex').team_input,null);
  assert.match(row(data,'F03-codex').warnings,/Invalid events/);
  assert.match(text(dir.path,'scorecard.csv'),/"x"",<svg>"/);
  const first = text(dir.path,'index.html');
  assert.doesNotMatch(first,/<svg>|private report/);
  exportResults(dir.path);
  assert.equal(first,text(dir.path,'index.html'));
  assert.equal(text(dir.path,file),'{"kind":');
});

test('all six missions match and generated column controls sort numbers with missing values last', () => {
  using dir = temp();
  for (let i=1;i<=6;i++) {
    const id = 'F0'+i;
    add(dir.path,id+'-codex',{graded:grade(true,i)});
    add(dir.path,id+'-orchestra',{events:[usage('plan-1',150)],graded:grade(true,i+1)});
    add(dir.path,id+'-pstack',{events:[
      usage('lead',10),{kind:'playbook'},
      {kind:'result',usage:{input_tokens:9,cache_read_input_tokens:0,cache_creation_input_tokens:1,output_tokens:1}},
    ],graded:grade(false,10)});
  }
  const data = exportResults(dir.path);
  assert.equal(arm(data,'orchestra').matched,6);
  assert.equal(arm(data,'orchestra').rank,1);
  assert.equal(arm(data,'orchestra').matched_fault_delta,6);
  assert.equal(arm(data,'orchestra').pass_rate_lower,1);
  assert.equal(arm(data,'pstack').team_tokens,66);
  assert.equal(arm(data,'pstack').tokens_per_pass,null);
  assert.equal(row(data,'F01-pstack').playbook,true);
  const html = text(dir.path,'index.html');
  assert.match(html,/18 of 18 graded/);
  const button = {};
  const th = {
    querySelector:()=>button,getAttribute:()=>th.order,
    setAttribute:(key,value)=>{th.order=value},removeAttribute:()=>{delete th.order},
  };
  const body = {
    rows:['','10','2'].map(value=>({cells:[{dataset:{value}}]})),
    append(...rows){this.rows=rows},
  };
  const table = {querySelectorAll:()=>[th],tBodies:[body]};
  const values = () => body.rows.map(r=>r.cells[0].dataset.value);
  new Script(html.match(/<script>([\s\S]+)<\/script>/)[1]).runInNewContext({document:{querySelectorAll:()=>[table]}});
  button.onclick();
  assert.deepEqual(values(),['2','10','']);
  button.onclick();
  assert.deepEqual(values(),['10','2','']);
});
