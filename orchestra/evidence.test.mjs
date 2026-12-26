import assert from 'node:assert/strict';
import test from 'node:test';
import {execute} from './run.mjs';
import {digest} from './snapshot.mjs';

// The check evaluates a data-driven assertion against the actual in-memory
// candidate. Model replies, command execution and delivery are simulated.
const source = 'forecast.json', spec = 'forecast.test.json';
const original = '{"mon":90,"wed":100}', fixed = '{"mon":90,"wed":90}';
const base = new Map([[source,Buffer.from(original)]]);
const assertion = (day='wed',label='forecast')=>JSON.stringify({day,expected:90,label});
const write = (call,path,content)=>call('write_file',{path,content});
const pass = {status:'pass',cases:[{id:0,status:'pass',evidence:'Wednesday is 90, matching the original failing assertion.'}]};
const missingProof = {status:'blocked',cases:[{id:0,status:'unknown',evidence:'Regression evidence missing for the final test.'}]};

function compare({files}) {
  if (!files.has(spec)) return {code:2,output:'Test file missing'};
  const {day,expected,label} = JSON.parse(files.get(spec));
  const actual = JSON.parse(files.get(source))[day];
  return actual===expected ? {code:0,output:day+' passed'} :
    {code:1,output:label+' · '+day+' expected '+expected+' got '+actual};
}

async function run({build,verify,check=compare}) {
  const brief = {request:'Correct the forecast and demonstrate a failing regression test first.',
    cases:['Wednesday shows 90.'],confirmed:true,repo:'fixture',model:'fake',effort:'medium',retries:0,
    checks:[['compare',spec]]};
  const task = {id:'forecast',goal:brief.request,writes:[source,spec],cases:[0],checks:[0],after:[]};
  const checks = [], delivered = [];
  const client = {async run(job) {
    const {workerId,prompt,instructions,tools,call} = job;
    const names = tools.map(t=>t.name);
    if (workerId.startsWith('research-')) return 'Forecast data is keyed by day.';
    if (workerId.startsWith('plan-')) return JSON.stringify({contract:'Daily amounts',assumption:'Stable keys',options:[],tasks:[task]});
    if (workerId.startsWith('build-')) {
      assert.ok(!names.includes('read_failure'));
      await build(call);
      await assert.rejects(call('read_failure',{index:0}),/unavailable/);
      return JSON.stringify({status:'complete',summary:'Private builder claim of test-first success'});
    }
    assert.match(workerId,/^verify-/);
    assert.doesNotMatch(prompt+instructions,/Private builder claim/);
    assert.ok(names.includes('read_failure'));
    assert.ok(!names.some(n=>['write_file','edit_file','delete_file'].includes(n)));
    await assert.rejects(call('write_file',{path:source,content:original}),/unavailable/);
    return JSON.stringify(await verify(job));
  }};
  const state = await execute({state:{brief},client,check,signal:new AbortController().signal,
    record:{event(){},save(){},check:row=>checks.push(row),deliver:patch=>delivered.push(patch.toString())},
    read:()=>new Map(base),patch:(_,files)=>Buffer.from(digest(files))});
  return {state,checks,delivered};
}

async function inspect(call) {
  assert.equal(await call('read_original',{path:source}),'1 '+original);
  assert.equal(await call('read_file',{path:source}),'1 '+fixed);
  return call('read_file',{path:spec});
}

for (const changed of [false,true]) {
  test('an unedited failure precedes the assertion failure and the final test '+(changed?'changes':'matches'),async()=>{
    const finalTest = changed ? assertion('mon') : assertion();
    const {state,checks,delivered} = await run({
      async build(call) {
        assert.match(await call('run_checks'),/Test file missing/);
        await write(call,spec,assertion());
        assert.match(await call('run_checks'),/wed expected 90 got 100/);
        await write(call,source,fixed);
        if (changed) await write(call,spec,finalTest);
      },
      async verify({call,prompt}) {
        assert.match(prompt,/wed expected 90 got 100/);
        assert.doesNotMatch(prompt,/"index":0,/);
        const first = JSON.parse(await call('read_failure',{index:0}));
        assert.equal(first.revision,digest(base));
        assert.deepEqual(first.changesFromBase,[]);
        const red = JSON.parse(await call('read_failure',{index:1}));
        assert.equal(red.revision,digest(new Map(base).set(spec,Buffer.from(assertion()))));
        assert.equal(red.output,'forecast · wed expected 90 got 100');
        assert.deepEqual(red.assignedCases,[0]);
        assert.deepEqual(red.changesFromBase,[[spec,changed?'differs from final':'same as final']]);
        assert.equal(await inspect(call),'1 '+finalTest);
        // The independent reviewer decides whether the test still proves the request.
        return red.changesFromBase[0][1]==='same as final' ? pass : missingProof;
      },
    });
    assert.deepEqual(checks.map(r=>[r.stage,r.code]),[['baseline',2],['worker-forecast',2],
      ['worker-forecast',1],['worker-forecast',0],['integrated',0]]);
    assert.equal(state.phase,changed?'blocked':'delivered');
    assert.deepEqual(delivered,changed?[]:[state.revision]);
  });
}

test('a fourth failure outside the prompt sample can be paged without satisfying file inspection',async()=>{
  const label = 'fourth '+'🧪'.repeat(9000)+'-'+'🧪'.repeat(9000)+' end';
  const {state,delivered} = await run({
    async build(call) {
      for (const name of ['first','second','third',label]) {
        await write(call,spec,assertion('wed',name));
        await call('run_checks');
      }
      await write(call,source,fixed);
    },
    async verify({call,prompt}) {
      assert.match(prompt,/indices 0 to 3/);
      assert.match(prompt,/third · wed expected/);
      assert.doesNotMatch(prompt,/fourth/);
      let text = '', pages = 0;
      for (;;) {
        const chunk = await call('read_failure',{index:3,offset:text.length});
        pages++;
        assert.ok(chunk.length<=16384 && pages<=4);
        assert.ok(chunk.isWellFormed());
        const next = chunk.match(/\nContinue at offset (\d+)$/);
        text += next ? chunk.slice(0,next.index) : chunk;
        if (!next) break;
        assert.equal(Number(next[1]),text.length);
      }
      assert.ok(pages>1);
      assert.equal(JSON.parse(text).output,label+' · wed expected 90 got 100');
      await assert.rejects(call('read_failure',{index:3,offset:text.indexOf('🧪')+1}),/Invalid offset/);
      assert.doesNotMatch(text,/Private builder claim/);
      await assert.rejects(call('read_failure',{index:4}),/Unknown failure/);
      await assert.rejects(call('read_failure',{index:3,offset:text.length}),/past the end/);
      for (const args of [{},{index:-1},{index:'3'},{index:3,offset:1.5},{index:3,path:source}])
        await assert.rejects(call('read_failure',args),/Invalid/);
      return pass;
    },
  });
  assert.equal(state.phase,'blocked');
  assert.match(state.reason,/did not perform .*read_file/);
  assert.deepEqual(delivered,[]);
});

test('a historical timeout is available for diagnosis and excluded from the test-first sample',async()=>{
  const {state} = await run({
    check(job) {
      const result = compare(job);
      if (result.code===1) throw new DOMException('deadline','TimeoutError');
      return result;
    },
    async build(call) {
      await write(call,spec,assertion());
      assert.match(await call('run_checks'),/timed out/);
      await write(call,source,fixed);
    },
    async verify({call,prompt}) {
      assert.match(prompt,/Timeouts and unrelated errors prove no regression/);
      assert.doesNotMatch(prompt,/"index":0,/);
      const timeout = JSON.parse(await call('read_failure',{index:0}));
      assert.equal(timeout.code,124);
      assert.equal(timeout.timedOut,true);
      assert.match(timeout.output,/timed out/);
      await inspect(call);
      return missingProof;
    },
  });
  assert.equal(state.phase,'blocked');
});
