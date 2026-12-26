import assert from 'node:assert/strict';
import test from 'node:test';
import {execute} from './run.mjs';
import {validatePlan} from './contract.mjs';
import {digest} from './snapshot.mjs';

// Two green local checks can still leave the reader and caller incompatible.
// Only the model is scripted in the first test. Run the check programs in the
// actual sandbox and ask Git to replay the delivery against the original tree.
function project() {
  const paths = ['reader.mjs','caller.mjs','report.mjs'];
  const base = new Map(paths.map(path=>[path,Buffer.from('export default 0;')]));
  const brief = {request:'Report the number read by the new caller.',confirmed:true,repo:'fixture',
    model:'fake',effort:'medium',retries:1,cases:['Report contains 42.'],
    checks:[
      "import read from './reader.mjs'; read();",
      "import call from './caller.mjs'; call(()=>({value:42, amount:42}));",
      "import read from './reader.mjs'; import call from './caller.mjs'; if(call(read)!==42) throw Error('reader mismatch');",
      "import report from './report.mjs'; if(report!==42) throw Error('wrong report');",
    ].map(code=>[process.execPath,'--input-type=module','-e',code])};
  const plan = {contract:'read returns {value}',assumption:'Integer amounts',options:[],
    tasks:paths.map((path,i)=>({
      id:path.split('.')[0],goal:'Report 42',writes:[path],cases:[0],checks:[i===2?3:i],
      after:i===2?['reader','caller']:[],gates:i===1?[2]:[],
    }))};
  const roles = [], delivered = [], checks = [];
  let saved = {brief};
  const edit = async (call,path,content)=>{
    await call('write_file',{path,content});
    return JSON.stringify({status:'complete',summary:'Scoped edit'});
  };
  const handlers = {
    research:()=> 'Three modules use a shared record.',
    plan:({instructions})=>{
      assert.match(instructions,/real caller/);
      return JSON.stringify(plan);
    },
    'build-reader':({call})=>edit(call,paths[0],'export default ()=>({value:42});'),
    'build-caller':({call})=>edit(call,paths[1],'export default read=>read().amount;'),
    'fix-caller':async({call,prompt})=>{
      assert.match(prompt,/reader mismatch/);
      assert.match(await call('run_checks'),/Check 2 exit 1/);
      return edit(call,paths[1],'export default read=>read().value;');
    },
    'build-report':async({call,prompt})=>{
      assert.match(prompt,/Previous combined checks/);
      assert.match(await call('read_file',{path:paths[1]}),/\.value/);
      return edit(call,paths[2],"import read from './reader.mjs'; import call from './caller.mjs'; export default call(read);");
    },
    verify:async({call})=>{
      for (const path of paths) {
        await call('read_file',{path});
        await call('read_original',{path});
      }
      return JSON.stringify({status:'pass',cases:[{id:0,status:'pass',evidence:'Report outputs 42'}]});
    },
  };
  const run = (overrides={})=>execute({
    state:structuredClone(saved),signal:new AbortController().signal,read:()=>new Map(base),
    client:{run(job){
      const role=job.workerId.replace(/-\d+$/,'');
      roles.push(role);
      return handlers[role](job);
    }},
    record:{event(){},check:r=>checks.push(r),deliver:p=>delivered.push(p),save:s=>{saved=structuredClone(s);}},
    ...overrides,
  });
  return {brief,plan,base,roles,delivered,checks,handlers,run};
}

test('a real combined check catches two compatible-looking units before report construction',async()=>{
  const {roles,checks,delivered,run,base}=project();
  const state = await run();
  assert.equal(state.phase,'delivered',state.reason);
  assert.deepEqual(roles.slice(-3),['fix-caller','build-report','verify']);
  assert.ok(checks.filter(r=>['worker-reader','worker-caller'].includes(r.stage)&&r.id<2).every(r=>r.code===0));
  assert.deepEqual(state.integration.map(r=>r.checks.find(c=>c.id===2).code),[1,0]);
  assert.equal(state.repairs,1);
  assert.equal(digest(base),state.base);
  assert.equal(state.results.length,4);
  assert.ok(state.results.every(r=>!r.code && r.revision===state.revision));
  assert.match(delivered[0].toString(),/report\.mjs/);
});

test('integration checks must be approved and owned by only one task per wave',()=>{
  const {plan,brief,base}=project();
  for (const gates of [[2],[4],[-1],[1,1],['1'],null]) {
    plan.tasks[0].gates=gates;
    assert.throws(()=>validatePlan(plan,brief,base),/integration gate/);
  }
});

const check = ({files,argv})=>({
  code:argv.at(-1).includes('reader mismatch') && !files.get('caller.mjs').includes('.value')?1:0,
  output:'reader mismatch',
});

test('a required gate timeout or exhausted retries prevents dependent work',async()=>{
  for (const timeout of [false,true]) {
    const {run,brief,roles,delivered}=project();
    if (!timeout) brief.retries=0;
    const result=await run({check:args=>{
      if (timeout && args.argv.at(-1).includes('reader mismatch') && args.files.get('reader.mjs').includes('42'))
        throw new DOMException('slow','TimeoutError');
      return check(args);
    }});
    assert.equal(result.phase,'blocked');
    assert.match(result.reason,timeout?/timed out/:/budget/);
    assert.equal(result.repairs,0);
    assert.deepEqual(roles.slice(2).sort(),['build-caller','build-reader']);
    assert.deepEqual(delivered,[]);
  }
});

test('one correction can clear two gates without spending a stale second assignment',async()=>{
  const {run,plan,roles}=project();
  plan.tasks[0].gates=[3];
  // Put caller first so its failure is the first due check.
  plan.tasks.unshift(plan.tasks.splice(1,1)[0]);
  const state=await run({check:args=>check({...args,argv:[args.argv.at(-1).replace('wrong report','reader mismatch')]})});
  assert.equal(state.phase,'delivered',state.reason);
  assert.deepEqual(roles.filter(r=>r.startsWith('fix-')),['fix-caller']);
  assert.deepEqual(state.integration.map(r=>r.checks.filter(c=>c.owner&&c.code).length),[2,0]);
});

test('a recurring gate is checked again with earlier evidence and a bounded repair count',async()=>{
  const {run,brief,handlers}=project();
  brief.retries=2;
  const correct=handlers['fix-caller'];
  let tries=0;
  handlers['fix-caller']=async job=>{
    if (tries++) {
      assert.match(job.prompt,/same path or check recurred/);
      return correct(job);
    }
    await job.call('write_file',{path:'caller.mjs',content:'export default read=>read().total;'});
    return '{"status":"complete","summary":"First attempt"}';
  };
  const state=await run({check});
  assert.equal(state.phase,'delivered',state.reason);
  assert.deepEqual(state.integration.map(r=>r.checks.find(c=>c.id===2).code),[1,1,0]);
  assert.equal(state.repairs,2);
});
