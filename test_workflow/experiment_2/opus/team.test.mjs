// No transport or model dependency. Only recorded inputs and fake tool calls.
import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,readFileSync,writeFileSync,existsSync,realpathSync,rmSync} from 'node:fs';
import {basename,dirname,join} from 'node:path';
import {tmpdir} from 'node:os';
import {deliver} from './team.mjs';
import {openWorkspace,hash} from './workspace.mjs';

const stages = [1,2,3,4];
const guide = 'Sample application index\nTryton modules are under trytond/.';
const research = 'Only the V1 workflow gets this text.';
const delivery = 'Shared outcomes.';
const briefs = stages.map(n => 'Owner packet '+n);
const record = n => 'operations/record-'+n+'.md';
const marker = n => 'Incoming evidence '+n;
const fixture = (arm='A') => ({
  starter:{
    'exchange/__init__.py':'',
    'exchange/erp.py':'# Currency adapter',
    'exchange/desk.py':'value = 0',
    'public/test_sample.py':'# Public contract',
    'operations/prior.md':'December draft',
  },
  updates:stages.map(n => ({[record(n)]:marker(n)})),
  library:{'trytond/modules/base.py':'value = 2'},
  map:arm==='B' ? guide : '',
});
const put = (ws,path,content) => ws.call('write_file',{path,content},{write:true});
const read = (dir,name) => readFileSync(join(dir,name),'utf8');
const json = (dir,name) => JSON.parse(read(dir,name));

function scratch(t) {
  const base = realpathSync(tmpdir());
  const dir = mkdtempSync(join(base,'opus-team-'));
  t.after(() => {
    const path = realpathSync(dir);
    assert.equal(path,dir);
    assert.equal(dirname(path),base);
    assert.match(basename(path),/^opus-team-[a-zA-Z0-9]+$/);
    rmSync(path,{recursive:true});
  });
  return dir;
}

function scenario(t,arm='A') {
  const events = [];
  const event = (type,data) => events.push({type,...data});
  const telemetry = {
    event,
    start:(worker_id,fields)=>event('start',{worker_id,...fields}),
    stage:(worker_id,stage)=>event('stage',{worker_id,stage}),
    end:(worker_id,status)=>event('end',{worker_id,status}),
    source:(worker_id,fields)=>event('source',{worker_id,...fields}),
  };
  const row = {arm,method:arm==='C'?'v1':'codex',repo_setup:arm==='B'?'guided':'original'};
  const control = new AbortController();
  return {
    row,telemetry,events,delivery,briefs,control,signal:control.signal,
    research:arm==='C'?research:'',dir:scratch(t),workspace:openWorkspace(fixture(arm)),
    transport:{run:async()=>assert.fail('Unexpected dispatch')},
    runChecks:async()=>assert.fail('Unexpected checks'),
  };
}

test('Source copies, searches and revisions expose exactly the current release',()=>{
  const input = fixture();
  const ws = openWorkspace(input);
  const fork = ws.fork();
  const alternate = fixture();
  alternate.updates[1][record(2)] = 'unreleased replacement';
  const twin = openWorkspace(alternate);
  assert.equal(twin.revision(),ws.revision());
  assert.equal(ws.revision(),openWorkspace(fixture('B')).revision());
  input.starter['exchange/desk.py'] = 'untrusted replacement';
  input.updates[1][record(2)] = 'changed after open';
  assert.equal(ws.get('exchange/desk.py'),'value = 0');
  assert.throws(()=>fork.advance());
  put(ws,'exchange/price.py','price = 99');
  for (const n of stages) {
    assert.equal(ws.stage,n);
    const listing = ws.call('search_repo',{query:''});
    const hits = ws.call('search_repo',{query:'incoming EVIDENCE'});
    for (const k of stages) {
      assert.equal(listing.includes(record(k)), k<=n);
      assert.equal(hits.includes(marker(k)), k<=n);
      if (k>n) {
        assert.equal(ws.get(record(k)),undefined);
        assert.throws(()=>ws.call('read_file',{path:record(k)}),/No repository text file/);
      } else {
        assert.equal(ws.call('read_file',{path:record(k)}),'1 '+marker(k));
      }
    }
    const snapshot = ws.fork();
    assert.equal(snapshot.get('exchange/price.py'),'price = 99');
    if (n<4) {
      ws.advance();
      assert.equal(snapshot.get(record(n+1)),undefined);
      assert.equal(snapshot.stage,n);
      if (n===1) {
        twin.advance();
        assert.equal(ws.get(record(2)),marker(2));
        assert.notEqual(twin.get(record(2)),ws.get(record(2)));
      }
    }
  }
  assert.throws(()=>ws.advance());
  assert.equal(fork.stage,1);
  assert.equal(fork.get(record(2)),undefined);
  assert.equal(fork.get('exchange/price.py'),undefined);
  assert.equal(ws.changesFromBaseline().length,1);
});

test('Fixtures reject aliases, path conflicts and unexpected evaluation or guidance material',()=>{
  for (const name of ['hidden/test_eval.py','operations/AGENTS.md','SCENARIO.md','docs/scenario.md',
                       'reference/answer.md','guides/method.md','trytond/lookalike.py',
                       'exchange/Erp.py','operations/NUL.txt','./ops/file.md','ops/x:zone',
                       'ops/../old.md','ops/\\invalid','C:/tmp/out.md','EXCHANGE/desk.py']) {
    const files = fixture();
    files.starter[name]='x';
    assert.throws(()=>openWorkspace(files), name);
  }
  for (const name of ['operations/prior.md','operations/PRIOR.md','operations/record-1.md',
                       'Operations/unseen.md','public/test_late.py','exchange/module.py','records/new.py']) {
    const files = fixture();
    files.updates[3][name]='x';
    assert.throws(()=>openWorkspace(files), name);
  }
  const damaged=fixture();
  damaged.updates[1]['docs/area']='x';
  damaged.updates[2]['docs/area/sheet.md']='y';
  assert.throws(()=>openWorkspace(damaged));
  assert.throws(()=>openWorkspace({...fixture(),updates:[{},{}]}));
  assert.throws(()=>openWorkspace({...fixture(),library:{'leak/secret.py':'x'}}));
  assert.throws(()=>openWorkspace({...fixture(),starter:{'exchange/code.py':'x\0'}}));
});

test('Builders can only change application Python and integrate non-conflicting edits atomically',()=>{
  const ws = openWorkspace(fixture('B'));
  for(const name of ['AGENTS.md','exchange/erp.py','exchange/ERP.py','exchange/__init__.py',
                     'exchange/Desk.py','exchange/../other.py','exchange/__pycache__/x.py',
                     'exchange/erp/__init__.py','exchange/ERP/facade.py',
                     'exchange/com2.py','exchange/foo.py:alternate','trytond/modules/base.py',
                     'public/test_sample.py',record(1),record(4)]) {
    assert.throws(()=>put(ws,name,'changed'),name);
  }
  assert.throws(()=>ws.call('write_file',{path:'exchange/new.py',content:'x'}));
  put(ws,'exchange/new.py','x=1');
  const child=ws.fork();
  put(child,'exchange/nested/line.py','subtotal = 0');
  put(child,'exchange/new.py','x=2');
  assert.throws(()=>put(child,'exchange/NESTED/other.py','x=1'));
  put(ws,'exchange/new.py','x=3');
  assert.throws(()=>ws.merge(child),/conflict/);
  assert.equal(ws.get('exchange/nested/line.py'),undefined);
  assert.throws(()=>ws.merge(openWorkspace(fixture()).fork()));
  put(ws,'exchange/new.py','x=1');
  assert.deepEqual(ws.merge(child),['exchange/new.py','exchange/nested/line.py']);
  assert.equal(ws.get('exchange/new.py'),'x=2');
  assert.deepEqual(ws.diff(),ws.changesFromBaseline());
});

for (const arm of ['A','B','C']) {
  test('Arm '+arm+' delivers four releases with private helper copies and no design prerequisite', async t=>{
    const data = scenario(t,arm);
    const {workspace:ws, events,dir} = data;
    const visible=[], helpers=[];
    let leadCall;
    data.runChecks=async (snapshot,label,id,stage)=>{
      assert.equal(snapshot.stage,stage);
      assert.equal(ws.stage,stage);
      assert.equal(label,'all');
      const files = snapshot.changesFromBaseline();
      assert.ok(files.some(change=>change.path==='exchange/test_invoice.py'));
      assert.ok(files.some(change=>change.path==='exchange/amount.py'));
      visible.push([id,stage]);
      if(stage<4) assert.equal(snapshot.get(record(stage+1)),undefined);
      return 'PASS';
    };
    data.transport.run=async ({workerId,prompt,instructions,tools,call})=>{
      const packet = JSON.stringify({prompt,instructions,tools});
      assert.equal(instructions.endsWith(guide),arm==='B');
      assert.equal(packet.includes('AGENTS.md'),arm==='B');
      assert.equal(packet.includes(research),workerId==='lead' && arm==='C');
      assert.ok(prompt.includes(delivery));
      assert.doesNotMatch(packet,/save a design|handoff|hidden\/|pilotapp|SCENARIO\.md/i);
      for(const n of stages) {
        assert.equal(prompt.includes(briefs[n-1]),n<=ws.stage);
        assert.ok(!packet.includes(marker(n)));
      }
      if(workerId!=='lead') {
        helpers.push(workerId);
        assert.ok(!tools.some(tool=>tool.name==='next_request'));
        assert.equal(await call('read_file',{path:'exchange/test_invoice.py'}),'1 # submitted coverage');
        await assert.rejects(call('read_file',{path:record(2)}),/No repository text file/);
        await assert.rejects(call('next_request'));
        if(workerId==='helper-1') {
          assert.ok(!tools.some(tool=>tool.name==='write_file'));
          await assert.rejects(call('write_file',{path:'exchange/forbidden.py',content:'x'}));
          return 'Read-only finding';
        }
        await call('write_file',{path:'exchange/amount.py',content:'amount = 2'});
        assert.equal(await call('run_checks'),'PASS');
        return 'Builder report';
      }
      leadCall=call;
      assert.equal(prompt,[ 'Request 1\n'+briefs[0], delivery, data.research ].filter(Boolean).join('\n\n'));
      await call('write_file',{path:'exchange/test_invoice.py',content:'# submitted coverage'});
      assert.equal(await call('read_notes'),'No saved notes yet.');
      const batch=call('assign_helpers',{jobs:[
        {role:'researcher',assignment:'Review a report'},
        {role:'builder',assignment:'Add an amount'},
      ]});
      assert.match(await call('next_request'),/Wait/);
      const reports=JSON.parse(await batch);
      assert.deepEqual(reports.map(r=>r.report),['Read-only finding','Builder report']);
      assert.equal(ws.get('exchange/amount.py'),undefined);
      assert.deepEqual(JSON.parse(await call('helper_patch',{worker_id:'helper-2'})),
        [{path:'exchange/amount.py',before:null,after:'amount = 2'}]);
      await call('integrate',{worker_id:'helper-2'});
      assert.equal(ws.get('exchange/amount.py'),'amount = 2');
      for (const stage of stages) {
        const requested=await call('requests');
        const listing=await call('search_repo',{query:''});
        const results=await call('search_repo',{query:'incoming evidence'});
        for(const n of stages) {
          assert.equal(requested.includes(briefs[n-1]),n<=stage);
          assert.equal(listing.includes(record(n)),n<=stage);
          assert.equal(results.includes(marker(n)),n<=stage);
        }
        assert.match(await call('run_checks',{label:'private'}),/Omit/);
        if(stage!==2) await call('write_file',{path:'exchange/release.py',content:'n = '+stage});
        if(stage!==3) assert.equal(await call('run_checks'),'PASS');
        if(stage<4) {
          assert.ok(!existsSync(join(dir,'release-'+stage+'.json')));
          const revision=ws.revision();
          const response=await call('next_request',stage===2 ? {summary:'optional'} : {});
          const saved=json(dir,'release-'+stage+'.json');
          assert.equal(saved.status,stage===2?'optional':'');
          assert.equal(saved.changes.find(c=>c.path==='exchange/release.py').after,
                       'n = '+(stage===2?1:stage));
          assert.equal(events.find(e=>e.type==='milestone'&&e.ordinal===stage).revision,revision);
          assert.ok(response.includes(briefs[stage]));
          assert.ok(!response.includes(marker(stage+1)));
          assert.equal(ws.stage,stage+1);
          assert.equal(ws.get(record(stage+1)),marker(stage+1));
        }
      }
      assert.match(await call('next_request'),/All four/);
      return 'Checked final release.';
    };
    const result=await deliver(data);
    assert.ok(result.submitted&&result.regression_added);
    assert.equal(result.requests_seen,4);
    assert.equal(result.patch_hash,hash(read(dir,'changes.json')));
    assert.deepEqual(json(dir,'changes.json'),ws.diff());
    assert.deepEqual(helpers,['helper-1','helper-2']);
    assert.deepEqual(visible,[['helper-2',1],['lead',1],['lead',2],['lead',4]]);
    assert.deepEqual(events.filter(e=>e.type==='release').map(e=>e.ordinal),stages);
    assert.equal(events.filter(e=>e.type==='helper_delivery'&&e.status==='completed').length,2);
    assert.equal(events.filter(e=>e.type==='integration').length,1);
    assert.ok(!events.some(e=>e.type==='handoff'));
    assert.ok(events.filter(e=>e.type==='start').every(e=>e.root_map_loaded===(arm==='B')));
    assert.ok(events.filter(e=>e.type==='input').every(e=>e.map_hash===(arm==='B'?hash(guide):null)));
    const milestones=events.filter(e=>['milestone','submission'].includes(e.type));
    assert.deepEqual(milestones.map(e=>e.changed),[true,false,true,true]);
    assert.deepEqual(milestones.map(e=>e.checked),[true,true,false,true]);
    const excerpts=events.filter(e=>e.type==='source'&&e.tool==='search_repo').flatMap(e=>e.excerpts);
    assert.ok(excerpts.some(e=>e.listing));
    assert.ok(excerpts.some(e=>e.source_revision===hash(marker(2))));
    await assert.rejects(leadCall('requests'),/Unavailable/);
  });
}

test('Reject mixed arms before dispatch',async t=>{
  const data=scenario(t);
  await assert.rejects(deliver({...data,research}),/guidance/);
  await assert.rejects(deliver({...data,workspace:openWorkspace(fixture('B'))}),/guidance/);
  await assert.rejects(deliver({...scenario(t,'B'),workspace:data.workspace}),/guidance/);
  await assert.rejects(deliver({...scenario(t,'C'),research:''}),/guidance/);
  await assert.rejects(deliver({...data,row:{...data.row,method:'v1'}}),/guidance/);
});

test('A failed snapshot cannot expose future records or overwrite prior evidence',async t=>{
  const data=scenario(t);
  const name='release-1.json';
  writeFileSync(join(data.dir,name),'previous');
  data.transport.run=async ({call})=>call('next_request');
  await assert.rejects(deliver(data),{code:'EEXIST'});
  assert.equal(data.workspace.stage,1);
  assert.equal(data.workspace.get(record(2)),undefined);
  assert.equal(read(data.dir,name),'previous');
  assert.ok(!data.events.some(e=>e.type==='milestone'));
});

test('Failed helpers have no mergeable edits and an early exit is a non-submission',async t=>{
  const data=scenario(t);
  data.transport.run=async ({call,workerId})=>{
    if(workerId==='lead') {
      const reports=JSON.parse(await call('assign_helpers',{jobs:[{role:'builder',assignment:'Work'}]}));
      assert.deepEqual(reports,[{worker_id:'helper-1',status:'failed'}]);
      assert.match(await call('integrate',{worker_id:'helper-1'}),/Choose/);
      return 'Incomplete';
    }
    await call('write_file',{path:'exchange/partial.py',content:'x=1'});
    throw Error('Failure in test double');
  };
  const result=await deliver(data);
  assert.equal(result.submitted,false);
  assert.equal(result.requests_seen,1);
  assert.deepEqual(json(data.dir,'changes.json'),[]);
  assert.ok(data.events.some(e=>e.type==='helper_delivery'&&e.status==='failed'));
  assert.ok(!data.events.some(e=>e.type==='submission'));
});
