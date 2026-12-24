import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempDisposableSync,writeFileSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {openClient} from './client.mjs';
import {resolveEffort} from './effort.mjs';
import {frame} from './agents.mjs';
import {validateBrief,verdict} from './contract.mjs';

test('fixed mode ignores ratings, adaptive mode keeps panel effort stable and uses a fresh rating per job',async()=>{
  const roles=['frame','research','researcher','plan','arena-frame','arena-candidate-1','arena-candidate-2',
    'arena-pick','arena-verify','build-ui','fix-ui','verify'];
  for (const fixed of ['low','medium','high','xhigh']) {
    validateBrief({model:'fake',effort:fixed,request:'demo'},true);
    for (const role of roles) assert.equal(resolveEffort(fixed,role,'hard'),fixed);
  }
  assert.deepEqual(roles.map(r=>resolveEffort('adaptive',r,'hard')),
    ['medium','high','xhigh','xhigh','high','high','high','xhigh','high','xhigh','xhigh','high']);
  for (const rating of ['high','constructor',undefined,{},['routine']])
    assert.throws(()=>resolveEffort('adaptive','build-ui',rating),/difficulty/);
  for(const effort of [null,{},'automatic','max'])
    assert.throws(()=>validateBrief({model:'fake',effort,request:'demo'},true),/effort/);
  await frame({run:({effort})=>assert.equal(effort,'medium')},{request:'demo',effort:'adaptive'});
  assert.throws(()=>verdict({status:'fix',owner:'ui',finding:'date',cases:[{id:0,status:'fail',evidence:'bad'}]},
    {effort:'adaptive',cases:['date']},[],{tasks:[{id:'ui'}]}),/repair difficulty/);
});

// Start a disposable Node stub in place of Codex. It sees the real app-server
// requests and returns the thread and turn settings independently.
const server = `
const lines=require('node:readline').createInterface({input:process.stdin});
const send=x=>console.log(JSON.stringify(x));
const settings=new Map();
lines.on('line',line=>{
  const {id,method,params:p}=JSON.parse(line);
  const reply=result=>send({id,result});
  if(method==='initialize')return reply({});
  if(method==='account/read')return reply({account:{type:'chatgpt'}});
  if(method==='thread/start'){
    const key='thread-'+id, level=p.config.model_reasoning_effort;
    settings.set(key,level);
    return reply({thread:{id:key,sessionId:key,ephemeral:true,environments:[]},
      isolatedDynamicTools:true,instructionSources:[],model:p.model,modelProvider:p.modelProvider,
      reasoningEffort:p.model==='mismatch'?'low':level,sandbox:{type:'readOnly',networkAccess:false},approvalPolicy:'never'});
  }
  if(method==='turn/start'){
    const threadId=p.threadId, turn={id:'turn-'+id,status:'completed'};
    reply({turn});
    send({method:'item/completed',params:{threadId,turnId:turn.id,item:{type:'agentMessage',text:settings.get(threadId)+'/'+p.effort}}});
    send({method:'turn/completed',params:{threadId,turn}});
  }
});
`;

test('concurrent Codex threads and turns agree on each worker effort, and mismatches stop before a turn', {timeout:15000},async()=>{
  using tmp=mkdtempDisposableSync(join(tmpdir(),'orchestra-effort-'));
  writeFileSync(join(tmp.path,'app-server'),server);
  const observed={};
  const connect=model=>openClient({cwd:tmp.path,codex:process.execPath,model,effort:'adaptive',trigger:null,
    signal:new AbortController().signal,onIsolation:(id,r)=>observed[id]=r.reasoning_effort});
  const job=(workerId,effort)=>({workerId,effort,prompt:'test',instructions:'test',tools:[]});
  const client=await connect('demo');
  try {
    await assert.rejects(client.run(job('bad')),/effort/);
    const results=await Promise.all([job('a','high'),job('b','xhigh'),job('c','medium')].map(j=>client.run(j)));
    assert.deepEqual(results,['high/high','xhigh/xhigh','medium/medium']);
    assert.deepEqual(observed,{a:'high',b:'xhigh',c:'medium'});
  } finally {await client.close()}
  const mismatch=await connect('mismatch');
  try {await assert.rejects(mismatch.run(job('d','high')),/effort mismatch/)}
  finally {await mismatch.close()}
  assert.equal(observed.d,undefined);
});

test('parallel jobs share one connection per effort and all opened clients close on failure',async()=>{
  const opened=[], closed=[];
  const client=await openClient({effort:'adaptive'},async ({effort})=>{
    opened.push(effort);
    if(effort==='xhigh') throw Error('startup failed');
    return {run:async()=>effort,close:async()=>closed.push(effort)};
  });
  const jobs=['medium','high','medium','high'].map(effort=>client.run({effort}));
  assert.deepEqual(await Promise.all(jobs),['medium','high','medium','high']);
  await assert.rejects(client.run({effort:'xhigh'}),/startup failed/);
  await assert.rejects(client.run({effort:'high'}),/startup failed/);
  await client.close();
  assert.deepEqual(opened,['medium','high','xhigh']);
  assert.deepEqual(closed,['medium','high']);
});

test('a mismatch on a helper connection cannot be hidden by a successful lead',async()=>{
  const client=await openClient({effort:'adaptive'},async ({effort})=>({
    async run() {
      if (effort==='xhigh') throw Error('Mission thread isolation, model or effort mismatch');
      await Promise.allSettled([client.run({effort:'xhigh'})]);
      return 'continued with partial evidence';
    },
    async close() {},
  }));
  await assert.rejects(client.run({effort:'high'}),/effort mismatch/);
  await client.close();
});
