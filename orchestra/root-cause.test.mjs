import test from 'node:test';
import assert from 'node:assert/strict';
import {repairGuidance} from './root-cause.mjs';
import {execute} from './run.mjs';

function entry(finding, failures={}, owner='csv', failedCheckIds=[0]) {
  const cases = [0,1].map(id=>({id,status:failures[id]?'fail':'pass',evidence:failures[id]??'Passing case'}));
  return {revision:'ab'.repeat(32),outcome:'fix',failedCheckIds,review:{status:'fix',owner,finding,cases}};
}

test('a repair starts with the current evidence, the first wrong decision and a scoped retest',()=>{
  const latest = entry('Wrong rate',{0:'CSV uses Friday'});
  const prompt = repairGuidance([latest],'csv');
  assert.match(prompt,/first wrong decision/);
  assert.match(prompt,/pattern within your assigned paths/);
  assert.match(prompt,/Recheck the original failure/);
  assert.match(prompt,/Case 0 · CSV uses Friday/);
  assert.doesNotMatch(prompt,/Earlier review|Passing case/);
  assert.doesNotMatch(repairGuidance([latest],'screen'),/CSV uses Friday/);
});

test('match the same failing case across owners, excluding unrelated cases even on one check',()=>{
  const history = [
    entry('Original cutoff error',{0:'Includes Friday'},'rule'),
    entry('Mixed report about date and rounding',{0:'Includes Thursday',1:'Rounding error'}),
    entry('Other defect',{1:'Missing decimals'}),
    entry('Cutoff still wrong',{0:'Includes Wednesday night'}),
  ];
  const prompt = repairGuidance(history,'csv');
  assert.match(prompt,/Original cutoff error/);
  assert.match(prompt,/Includes Friday/);
  assert.match(prompt,/Includes Thursday/);
  assert.match(prompt,/Includes Wednesday night/);
  assert.match(prompt,/shared assumption/);
  assert.doesNotMatch(prompt,/Mixed report|Rounding|Other defect|Missing decimals|Passing case/);
});

test('check-only history requires a shared failed check or an exact finding on an older run',()=>{
  const latest = entry('Tax export fails');
  const old = entry('Tax export fails');
  delete old.failedCheckIds;
  assert.match(repairGuidance([old,latest],'csv'),/Earlier review/);
  assert.doesNotMatch(repairGuidance([entry('Tax export fails',{},'csv',[1]),latest],'csv'),/Earlier review/);
  assert.doesNotMatch(repairGuidance([old,entry('Unrelated issue')],'csv'),/Earlier review/);
  assert.doesNotMatch(repairGuidance([entry('Case changed',{1:'Missing row'}),latest],'csv'),/Earlier review/);
  const unknown = entry('Evidence missing');
  unknown.review.cases[0].status = 'unknown';
  assert.doesNotMatch(repairGuidance([unknown,latest],'csv'),/Earlier review/);
  const mixed = repairGuidance([entry('Tax and date errors',{},'csv',[0,1]),latest],'csv');
  assert.match(mixed,/Failed checks 0/);
  assert.doesNotMatch(mixed,/Tax and date errors|Failed checks 0, 1/);
});

test('only two recent matching reviews survive a large history and long excerpts',()=>{
  const history = Array.from({length:20},(_,i)=>entry('Issue '+i+' '+'x'.repeat(5000),
    {0:'trace '+i+' '+'y'.repeat(5000),1:'z'.repeat(5000)}));
  const prompt = repairGuidance(history,'csv');
  assert.match(prompt,/Issue 18 /);
  assert.match(prompt,/Issue 17 /);
  assert.doesNotMatch(prompt,/Issue 16 |trace 16 /);
  assert.ok(prompt.length<3000);
});

test('a failed check on verifier rerun only reaches its repairer, keeping the next review independent',async()=>{
  const brief = {request:'Export historical forecasts.',confirmed:true,repo:'fixture',model:'fake',effort:'medium',
    cases:['The CSV includes an amount.'],checks:[['compare-broker']],retries:2};
  const task = {id:'csv',goal:brief.request,cases:[0],checks:[0],after:[],writes:['csv']};
  const base = new Map([['csv',Buffer.from('empty')]]);
  const edits = [], delivered = [];
  let rerun = false;
  const client = {async run({workerId,prompt,instructions,call}) {
    const role = workerId.replace(/-\d+$/,'');
    if (role==='research') return 'The CSV stores broker and amount.';
    if (role==='plan') return JSON.stringify({contract:'Compare broker and amount',assumption:'Stable broker IDs',options:[],tasks:[task]});
    if (role==='verify') {
      assert.doesNotMatch(prompt+instructions,/Private repair|Broker finding|Earlier review/);
      assert.match(instructions,/all concrete instances/);
      assert.match(instructions,/Do not add requirements/);
      await call('read_original',{path:'csv'});
      const row = await call('read_file',{path:'csv'});
      rerun = true;
      const log = await call('run_checks');
      rerun = false;
      const cases = [{id:0,status:'pass',evidence:row}];
      return JSON.stringify(log.includes('exit 0') ? {status:'pass',cases}
        : {status:'fix',owner:'csv',finding:'Broker finding '+edits.length,cases});
    }
    assert.equal(role,edits.length?'fix-csv':'build-csv');
    edits.push(prompt);
    await call('write_file',{path:'csv',content:['A:90','B:90','C:90'][edits.length-1]});
    return JSON.stringify({status:'complete',summary:'Private repair notes'});
  }};
  const state = await execute({state:{brief},client,signal:new AbortController().signal,
    record:{event(){},save(){},check(){},deliver:patch=>delivered.push(patch.toString())},
    read:()=>new Map(base),patch:(_,files)=>files.get('csv'),
    check:({files})=>({code:rerun && files.get('csv').toString()!=='C:90'?1:0,output:'broker check'})});
  assert.deepEqual(delivered,['C:90']);
  assert.equal(state.repairs,2);
  assert.doesNotMatch(edits[0],/first wrong decision/);
  assert.doesNotMatch(edits[1],/Earlier review/);
  assert.match(edits[2],/Broker finding 2/);
  assert.match(edits[2],/Broker finding 1/);
  assert.match(edits[2],/Failed checks 0/);
});
