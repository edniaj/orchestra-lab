import {test} from 'node:test';
import assert from 'node:assert/strict';
import {bundle,diff,ledger,gradeDelivery,retain,storeResult} from './study.mjs';
import {loadMission} from './grader.mjs';
import manifest from './missions.json' with {type:'json'};

test('all six confirmed briefs carry the four original requests, identical delivery and evidence, no navigation',
  {skip:(process.platform!=='win32'||process.env.ORCHESTRA_LAB_HOST!=='1') && 'Requires the original benchmark fixture'},()=>{
  const hashes=new Set();
  for (const {id} of manifest.missions) {
    const m=loadMission(id), {files,prompt,revision}=bundle(m);
    assert.equal(files.size,5797);
    hashes.add(revision);
    assert.ok(prompt.includes(m.delivery));
    let at=0;
    for(const brief of m.briefs){
      at=prompt.indexOf(brief,at);
      assert.ok(at>=0);
      at+=brief.length;
    }
    assert.equal(diff(files,new Map(files)).length,0);
    const changed=new Map(files);
    changed.set('exchange/test_new.py',Buffer.from('ok'));
    assert.deepEqual(diff(files,changed),[{path:'exchange/test_new.py',before:null,after:'ok'}]);
    changed.set('public/test_legacy.py',Buffer.from('bad'));
    assert.throws(()=>diff(files,changed),/Protected/);
    assert.throws(()=>bundle({...m,starter:{'SCENARIO.md':'map'}}),/guidance/);
  }
  assert.equal(hashes.size,6);
});

test('a passing but unsubmitted edit earns no pass',()=>{
  const g={one_shot_pass:true};
  const row=gradeDelivery({submitted:false},g);
  assert.equal(row.one_shot_pass,false);
  assert.equal(row.diagnostic_pass,true);
  assert.equal(gradeDelivery({submitted:true},g).one_shot_pass,true);
});

test('cleanup and transient result-write errors preserve the same first submission',async ()=>{
  const receipt={submitted:true},logs=[];
  const value=await retain(async done=>{done(receipt);throw Error('close failed')},e=>logs.push(e));
  assert.equal(value,receipt);
  assert.equal(logs[0].kind,'cleanup-failed');
  await assert.rejects(retain(async()=>{throw Error('host failed')},assert.fail),/host failed/);
  const writes=[];
  storeResult('fixture',value,(_,name,data)=>{
    writes.push([name,data]);
    if(writes.length===1)throw Error('write busy');
  });
  assert.deepEqual(writes,[['result.json',receipt],['result.json',receipt]]);
});

test('token limits count cached inputs once, and stop at a higher native final total',()=>{
  const ctl=new AbortController(),log=ledger({input:80,output:50},ctl);
  log({kind:'usage',input:51,cached:40,output:2});
  log({kind:'usage',input:29,cached:4,output:3});
  assert.equal(ctl.signal.aborted,false);
  log({kind:'result',usage:{input_tokens:2,cache_read_input_tokens:70,cache_creation_input_tokens:9,output_tokens:5}});
  assert.equal(ctl.signal.aborted,true);
});

test('native whole-team usage can exhaust the budget even if the lead is under it',()=>{
  for (const usage of [undefined,{input_tokens:40,output_tokens:2}]){
    const ctl=new AbortController(),log=ledger({input:80,output:50},ctl);
    log({kind:'usage',input:40,cached:4,output:2});
    log({kind:'result',usage,modelUsage:{
      primary:{inputTokens:20,cacheReadInputTokens:20,outputTokens:2},
      secondary:{inputTokens:20,cacheCreationInputTokens:21,outputTokens:3},
    }});
    assert.equal(ctl.signal.aborted,true);
  }
});
