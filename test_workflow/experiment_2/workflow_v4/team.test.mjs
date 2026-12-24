// No transport or model dependency. Only recorded inputs and fake tool calls.
import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,readFileSync,writeFileSync,existsSync,realpathSync,rmSync} from 'node:fs';
import {basename,dirname,join} from 'node:path';
import {tmpdir} from 'node:os';
import {createTelemetry} from '../../runner/telemetry.mjs';
import {deliver as deliverV3} from '../tryton_v3/team.mjs';
const state = join(import.meta.dirname, '../../../.benchmarks/tryton-v3');
import {deliver} from './team.mjs';
import {openWorkspace,hash} from './workspace.mjs';

const stages = [1,2,3,4];
const guide = 'Sample application index\nTryton modules are under trytond/.';
const methods = {A:'codex', B:'codex', C:'v1', D:'v1_5', R:'ryan', P:'pstack', X:'dex'};
const recipes = Object.fromEntries(Object.entries(methods).map(([arm,method])=>{
  const path = method==='v1_5' ? 'v1_5/research.md' : 'research/'+method+'.md';
  return [arm,method==='codex' ? '' : readFileSync(join(import.meta.dirname,'../..',path),'utf8')];
}));
const handoff = 'Observed value = 0 at handoff/intake.py line 1. Verify compatibility.';
const delivery = 'Shared outcomes.';
const briefs = stages.map(n => 'Owner packet '+n);
const record = n => 'operations/record-'+n+'.md';
const marker = n => 'Incoming evidence '+n;
const fixture = (arm='A') => ({
  starter:{
    'handoff/__init__.py':'',
    'handoff/models.py':'# Data model',
    'handoff/intake.py':'value = 0',
    'public/test_sample.py':'# Public contract',
    'operations/prior.md':'December draft',
  },
  updates:stages.map(n => ({[record(n)]:marker(n)})),
  library:{
    'trytond/modules/base/a.py':'value = 2',
    'trytond/modules/base/tests/test_public.py':'# Protected',
    'trytond/modules/base/test/more.py':'# Protected',
    'trytond/modules/base/test_api.py':'# Protected',
    'trytond/model/example.py':'# Sample',
    'django/desk/amount.py':'amount = 1',
    'django/desk/__init__.py':'',
    'django_checkout/tests/desk.py':'# Test',
  },
  map:arm==='B' ? guide : '',
});
const put = (ws,path,content) => ws.call('write_file',{path,content},{write:true});
const read = (dir,name) => readFileSync(join(dir,name),'utf8');
const json = (dir,name) => JSON.parse(read(dir,name));

function scratch(t) {
  const base = realpathSync(tmpdir());
  const dir = mkdtempSync(join(base,'v4-team-'));
  t.after(() => {
    const path = realpathSync(dir);
    assert.equal(path,dir);
    assert.equal(dirname(path),base);
    assert.match(basename(path),/^v4-team-[a-zA-Z0-9]+$/);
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
  const row = {arm,method:methods[arm],repo_setup:arm==='B'?'guided':'original'};
  const control = new AbortController();
  return {
    row,telemetry,events,delivery,briefs,control,signal:control.signal,
    research:recipes[arm],dir:scratch(t),workspace:openWorkspace(fixture(arm)),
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
  input.starter['handoff/intake.py'] = 'untrusted replacement';
  input.updates[1][record(2)] = 'changed after open';
  assert.equal(ws.get('handoff/intake.py'),'value = 0');
  assert.throws(()=>fork.advance());
  put(ws,'exchange/test_price.py','price = 99');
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
    assert.equal(snapshot.get('exchange/test_price.py'),'price = 99');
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
  assert.equal(fork.get('exchange/test_price.py'),undefined);
  assert.equal(ws.changesFromBaseline().length,1);
});

test('Fixtures reject aliases, path conflicts and unexpected evaluation or guidance material',()=>{
  for (const name of ['hidden/test_eval.py','operations/AGENTS.md','SCENARIO.md','docs/scenario.md',
                       'reference/answer.md','guides/method.md','trytond/lookalike.py',
                       'handoff/Intake.py','django/pkg.py','Django_checkout/report.md','operations/NUL.txt','./ops/file.md','ops/x:zone',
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
  for(const name of ['AGENTS.md','handoff/models.py','handoff/__init__.py','exchange/__init__.py',
                     'handoff/alias.py','handoff/Intake.py','exchange/extra.py','django/new.py',
                     'trytond/modules/base/tests/test_public.py','trytond/modules/base/test/more.py',
                     'trytond/modules/base/test_api.py','trytond/model/new.py','django/desk/__init__.py',
                     'django_checkout/tests/desk.py','trytond/modules/base/A.py',
                     'exchange/Desk.py','exchange/../other.py','exchange/__pycache__/x.py',
                     'exchange/erp/__init__.py','exchange/ERP/facade.py',
                     'exchange/com2.py','exchange/foo.py:alternate','trytond/modules/base.py',
                     'public/test_sample.py',record(1),record(4)]) {
    assert.throws(()=>put(ws,name,'changed'),name);
  }
  assert.throws(()=>ws.call('write_file',{path:'exchange/test_new.py',content:'x'}));
  put(ws,'exchange/test_new.py','x=1');
  const child=ws.fork();
  put(child,'trytond/model/example.py','subtotal = 0');
  put(child,'exchange/test_new.py','x=2');
  assert.throws(()=>put(child,'exchange/test_NEW.py','x=1'));
  put(ws,'exchange/test_new.py','x=3');
  assert.throws(()=>ws.merge(child),/conflict/);
  assert.equal(ws.get('trytond/model/example.py'),'# Sample');
  assert.throws(()=>ws.merge(openWorkspace(fixture()).fork()));
  put(ws,'exchange/test_new.py','x=1');
  assert.deepEqual(ws.merge(child),['exchange/test_new.py','trytond/model/example.py']);
  assert.equal(ws.get('exchange/test_new.py'),'x=2');
  assert.deepEqual(ws.diff(),ws.changesFromBaseline());
});

for (const arm of Object.keys(methods)) {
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
      assert.ok(files.some(change=>change.path==='django/desk/amount.py'));
      visible.push([id,stage]);
      if(stage<4) assert.equal(snapshot.get(record(stage+1)),undefined);
      return 'PASS';
    };
    data.transport.run=async ({workerId,prompt,instructions,tools,call})=>{
      const packet = JSON.stringify({prompt,instructions,tools});
      assert.equal(instructions.endsWith(guide),arm==='B');
      assert.equal(packet.includes('AGENTS.md'),arm==='B');
      for (const [key,recipe] of Object.entries(recipes)) {
        if (recipe) assert.equal(prompt.includes(recipe),arm===key &&
          workerId===(arm==='X'?'lead-research':'lead'));
      }
      assert.ok(prompt.includes(delivery));
      assert.match(instructions,/preconfigured Django handoff/);
      assert.match(instructions,/@with_transaction/);
      assert.doesNotMatch(packet,/save a design|export_data|modelstorage|jsonl|hidden\/|pilotapp|SCENARIO\.md/i);
      for(const n of stages) {
        assert.equal(prompt.includes(briefs[n-1]),n<=ws.stage);
        assert.ok(!packet.includes(marker(n)));
      }
      if(workerId==='lead-research') {
        assert.equal(arm,'X');
        assert.equal(prompt,['Request 1\n'+briefs[0], delivery, recipes.X].join('\n\n'));
        assert.match(instructions,/saved automatically/);
        assert.equal(await call('read_file',{path:'handoff/intake.py'}),'1 value = 0');
        return handoff;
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
        await call('write_file',{path:'django/desk/amount.py',content:'amount = 2'});
        assert.equal(await call('run_checks'),'PASS');
        return 'Builder report';
      }
      leadCall=call;
      const assignment=arm==='X'?'Research handoff\n'+handoff:data.research;
      assert.equal(prompt,[ 'Request 1\n'+briefs[0], delivery, assignment ].filter(Boolean).join('\n\n'));
      await call('write_file',{path:'exchange/test_invoice.py',content:'# submitted coverage'});
      assert.equal(await call('read_notes'),arm==='X'?'RESEARCH\n'+handoff:'No saved notes yet.');
      const batch=call('assign_helpers',{jobs:[
        {role:'researcher',assignment:'Review a report'},
        {role:'builder',assignment:'Add an amount'},
      ]});
      assert.match(await call('next_request'),/Wait/);
      const reports=JSON.parse(await batch);
      assert.deepEqual(reports.map(r=>r.report),['Read-only finding','Builder report']);
      assert.equal(ws.get('django/desk/amount.py'),'amount = 1');
      assert.deepEqual(JSON.parse(await call('helper_patch',{worker_id:'helper-2'})),
        [{path:'django/desk/amount.py',before:'amount = 1',after:'amount = 2'}]);
      await call('integrate',{worker_id:'helper-2'});
      assert.equal(ws.get('django/desk/amount.py'),'amount = 2');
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
        if(stage!==2) await call('write_file',{path:'trytond/modules/base/a.py',content:'n = '+stage});
        if(stage!==3) assert.equal(await call('run_checks'),'PASS');
        if(stage<4) {
          assert.ok(!existsSync(join(dir,'release-'+stage+'.json')));
          const revision=ws.revision();
          const response=await call('next_request',stage===2 ? {summary:'optional'} : {});
          const saved=json(dir,'release-'+stage+'.json');
          assert.equal(saved.status,stage===2?'optional':'');
          assert.equal(saved.changes.find(c=>c.path==='trytond/modules/base/a.py').after,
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
    assert.equal(events.filter(e=>e.type==='handoff').length,arm==='X'?1:0);
    assert.deepEqual(events.filter(e=>e.type==='start'&&e.role==='lead').map(e=>e.worker_id),
      arm==='X'?['lead-research','lead']:['lead']);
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

test('Non-Dex leads and helpers receive byte-identical V3 packets for the same assignment',async t=>{
  async function packets(run,arm,research) {
    const data=scenario(t,arm);
    data.research=research;
    data.transport.run=async ({workerId,call})=>{
      if (workerId==='lead') await call('assign_helpers',{jobs:[
        {role:'researcher',assignment:'Read intake'},
        {role:'builder',assignment:'Inspect tests'},
      ]});
      return 'Offline packet comparison';
    };
    await run(data);
    return ['lead','helper-1','helper-2'].map(id=>read(data.dir,id+'-input.json'));
  }
  for (const arm of ['A','B','C','D','R','P']) {
    // V3 uses C for a supplied research recipe on an ordinary checkout.
    const reference=await packets(deliverV3,recipes[arm]?'C':arm,recipes[arm]);
    assert.deepEqual(await packets(deliver,arm,recipes[arm]),reference,arm);
  }
});

test('Reject mixed arms before dispatch',async t=>{
  for (const arm of Object.keys(methods)) {
    const data=scenario(t,arm);
    const other=arm==='B'?'A':'B';
    await assert.rejects(deliver({...data,research:data.research?'   ':recipes.C}),/guidance/);
    await assert.rejects(deliver({...data,workspace:openWorkspace(fixture(other))}),/guidance/);
    await assert.rejects(deliver({...data,row:{...data.row,repo_setup:arm==='B'?'original':'guided'}}),/guidance/);
    await assert.rejects(deliver({...data,row:{...data.row,method:arm==='C'?'codex':'v1'}}),/guidance/);
    await assert.rejects(deliver({...data,row:{...data.row,arm:'invalid'}}),/guidance/);
    assert.deepEqual(data.events,[]);
  }
});

function meteredDex(t,input=10000) {
  const data=scenario(t,'X');
  data.telemetry=createTelemetry({dir:data.dir,runId:'offline',row:data.row,
    model:'offline',trigger:null,limits:{input,output:1000},
    onLimit:reason=>data.control.abort(Error(reason))});
  data.charge=(id,tokens)=>data.telemetry.usage(id,{input_tokens:tokens,
    output_tokens:tokens/10,cached_input_tokens:0,window_tokens:258400});
  data.journal=()=>read(data.dir,'events.jsonl').trim().split(/\r?\n/).map(line=>JSON.parse(line));
  return data;
}

test('Dex restricts research, transfers one note and charges both fresh leads and all helpers',async t=>{
  const data=meteredDex(t);
  const {dir,workspace:ws,charge}=data;
  const revision=ws.revision();
  let researchCall;
  data.runChecks=async (copy,label,id,stage)=>{
    assert.equal(id,'lead-research');
    assert.equal(copy.revision(),revision);
    assert.equal(stage,1);
    assert.equal(label,'all');
    return 'PASS';
  };
  data.transport.run=async ({workerId,prompt,instructions,tools,call})=>{
    assert.equal(await call('requests'),'Request 1\n'+briefs[0]);
    assert.ok(prompt.includes(delivery));
    assert.ok(instructions.includes(revision));
    const names=tools.map(tool=>tool.name);
    if (workerId==='lead-research') {
      researchCall=call;
      charge(workerId,900);
      assert.match(instructions,/read-only copy/);
      for (const tool of ['next_request','write_file','edit_file','helper_patch','integrate','save_note']) {
        assert.ok(!names.includes(tool));
        await assert.rejects(call(tool),/Unavailable/);
      }
      const assignment=tools.find(tool=>tool.name==='assign_helpers').inputSchema.properties.jobs;
      assert.equal(assignment.maxItems,3);
      assert.deepEqual(assignment.items.properties.role.enum,['researcher']);
      const jobs=[1,2,3].map(n=>({role:'researcher',assignment:'Check source '+n}));
      assert.match(await call('assign_helpers',{jobs:[...jobs,jobs[0]]}),/one to three/);
      assert.match(await call('assign_helpers',{jobs:[jobs[0],{role:'builder',assignment:'Edit'}]}),/Only read-only/);
      assert.equal(await call('run_checks'),'PASS');
      const batch=call('assign_helpers',{jobs});
      assert.match(await call('assign_helpers',{jobs}),/single batch/);
      const reports=JSON.parse(await batch);
      assert.deepEqual(reports.map(r=>r.worker_id),['helper-1','helper-2','helper-3']);
      assert.ok(reports.every(r=>r.report==='Private research detail' && r.files.length===0));
      return handoff;
    }
    if (workerId==='lead') {
      charge(workerId,600);
      await assert.rejects(researchCall('requests'),/Unavailable/);
      assert.equal(read(dir,'lead-research-report.md'),handoff);
      assert.equal(prompt,['Request 1\n'+briefs[0],delivery,'Research handoff\n'+handoff].join('\n\n'));
      assert.match(instructions,/reopen key references/);
      assert.equal(await call('read_notes'),'RESEARCH\n'+handoff);
      assert.ok(names.includes('write_file'));
      const reports=JSON.parse(await call('assign_helpers',{jobs:[{role:'builder',assignment:'Edit'}]}));
      assert.equal(reports[0].worker_id,'helper-4');
      assert.match(await call('integrate',{worker_id:'helper-4'}),/Integrated/);
      for (const stage of [2,3,4]) assert.ok((await call('next_request')).includes(briefs[stage-1]));
      return 'Integrated release.';
    }
    charge(workerId,100);
    assert.ok(!names.includes('assign_helpers'));
    if (workerId==='helper-4') {
      await call('write_file',{path:'handoff/intake.py',content:'value = 1'});
      return 'Updated intake';
    }
    assert.ok(!names.includes('write_file'));
    assert.ok(!names.includes('next_request'));
    await assert.rejects(call('write_file',{path:'handoff/intake.py',content:'bad'}),/Unavailable/);
    await assert.rejects(call('read_file',{path:record(2)}),/No repository text file/);
    return 'Private research detail';
  };
  const result=await deliver(data);
  assert.ok(result.submitted);
  const score=data.telemetry.finish(result);
  assert.equal(score.handoffs,1);
  assert.equal(score.helpers_launched,4);
  assert.equal(score.max_parallel_helpers,3);
  assert.equal(score.main_peak_input_tokens,900);
  assert.equal(score.main_input_tokens,1500);
  assert.equal(score.helper_input_tokens,400);
  assert.equal(score.team_input_tokens,1900);
  assert.equal(score.main_output_tokens,150);
  assert.equal(score.helper_output_tokens,40);
  assert.equal(score.team_output_tokens,190);
  const journal=data.journal();
  const starts=journal.filter(e=>e.type==='worker_start');
  assert.deepEqual(starts.map(e=>[e.worker_id,e.role,e.parent_id]),[
    ['lead-research','lead',null],['helper-1','researcher','lead-research'],
    ['helper-2','researcher','lead-research'],['helper-3','researcher','lead-research'],
    ['lead','lead',null],['helper-4','builder','lead'],
  ]);
  const note=journal.find(e=>e.type==='handoff');
  assert.equal(note.worker_id,'lead-research');
  assert.equal(note.to,'lead');
  assert.equal(note.ordinal,1);
  assert.equal(note.revision,revision);
  assert.equal(note.path,'lead-research-report.md');
  assert.equal(note.content_hash,hash(read(dir,note.path)));
  assert.ok(journal.find(e=>e.type==='worker_end'&&e.worker_id==='lead-research').event_no<note.event_no);
  assert.ok(note.event_no<starts[4].event_no);
  for (const event of journal.filter(e=>e.type==='input')) {
    assert.equal(event.packet_hash,hash(read(dir,event.file)));
    assert.equal(event.revision,revision);
    assert.equal(event.ordinal,1);
    assert.equal(event.map_hash,null);
  }
});

test('Dex records an empty handoff as a non-submission and never silently omits research',async t=>{
  const data=scenario(t,'X');
  data.transport.run=async ({workerId})=>{
    assert.equal(workerId,'lead-research');
    return '  ';
  };
  const result=await deliver(data);
  assert.equal(result.submitted,false);
  assert.equal(result.requests_seen,1);
  assert.deepEqual(json(data.dir,'changes.json'),[]);
  assert.equal(read(data.dir,'lead-research-report.md'),'  ');
  assert.ok(!existsSync(join(data.dir,'lead-input.json')));
  assert.ok(data.events.some(e=>e.type==='handoff_missing'));
  assert.ok(!data.events.some(e=>e.type==='handoff'));
});

test('Dex shares a single budget across the restart',async t=>{
  const data=meteredDex(t,1000);
  data.transport.run=async ({workerId,call})=>{
    data.charge(workerId,workerId==='lead-research'?600:400);
    if (workerId==='lead-research') return handoff;
    await call('next_request');
    return 'Should have stopped';
  };
  await assert.rejects(deliver(data),/input_token_limit/);
  const score=data.telemetry.finish();
  assert.equal(score.handoffs,1);
  assert.equal(score.main_input_tokens,1000);
  assert.equal(data.workspace.stage,1);
  assert.ok(!existsSync(join(data.dir,'changes.json')));
  assert.deepEqual(data.journal().filter(e=>e.type==='limit').map(e=>e.worker_id),['lead']);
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
    await call('write_file',{path:'handoff/intake.py',content:'x=1'});
    throw Error('Failure in test double');
  };
  const result=await deliver(data);
  assert.equal(result.submitted,false);
  assert.equal(result.requests_seen,1);
  assert.deepEqual(json(data.dir,'changes.json'),[]);
  assert.ok(data.events.some(e=>e.type==='helper_delivery'&&e.status==='failed'));
  assert.ok(!data.events.some(e=>e.type==='submission'));
});

test('Pinned checkout preserves complete source bytes on large edits, reverts and helper integration', () => {
  const raw=readFileSync(join(state,'catalog.json'));
  const pin=json(import.meta.dirname,'../tryton_v3/catalog.lock.json');
  assert.equal(hash(raw),pin.catalog_sha256);
  const library=JSON.parse(raw);
  const ws=openWorkspace({...fixture(),library});
  const before=ws.revision();
  const child=ws.fork();
  const target=['trytond/modules/account_invoice/invoice.py','django/db/models/sql/query.py',
                'trytond/model/modelstorage.py','handoff/intake.py'];
  const changes=[];
  for (const path of target) {
    const old=ws.get(path);
    if (!path.startsWith('handoff/')) assert.ok(old.length>80000);
    const old_text=old.slice(-2500);
    const new_text=old_text+'\n# checked by builder\n';
    const after=old+'\n# checked by builder\n';
    let receipt;
    child.call('edit_file',{path,old_text,new_text},{write:true,patch:row=>{receipt=row;}});
    assert.deepEqual(receipt,{tool:'edit_file',path,before_hash:hash(old),after_hash:hash(after),
                              before_chars:old.length,after_chars:after.length});
    changes.push({path,before:old,after});
    assert.equal(ws.get(path), old);
  }
  assert.deepEqual(child.changesFromBaseline(),changes);
  assert.deepEqual(ws.merge(child),target);
  assert.equal(ws.revision(),child.revision());
  assert.deepEqual(ws.diff(),changes);
  for (const {path,before} of changes) put(ws,path,before);
  assert.deepEqual(ws.diff(),[]);
  assert.equal(ws.revision(),before);
  for (const path of ['trytond/pool.py','django/__init__.py','django/test/client.py',
                       'django_checkout/docs/index.txt','django/db/models/missing.py']) {
    assert.throws(()=>put(ws,path,'# unauthorized'));
    assert.throws(()=>ws.call('edit_file',{path,old_text:'x',new_text:'y'},{write:true}),/Protected/);
  }
});

test('Real catalog search pages contain exact path and excerpt receipts across both checkouts', () => {
  const library=json(state,'catalog.json');
  const ws=openWorkspace({...fixture(),library});
  for (const prefix of ['django/','django_checkout/','trytond/modules/']) {
    const paths=Object.keys(library).filter(path=>path.startsWith(prefix)).sort();
    let receipt;
    const source=r=>{receipt=r;};
    for (const skip of [0,50,paths.length-2,paths.length]) {
      const output=ws.call('search_repo',{query:'',prefix,skip},{source});
      assert.equal(output,paths.slice(skip,skip+50).join('\n')||'No matches.');
      assert.equal(receipt.content_hash,hash(output));
      assert.deepEqual(receipt.excerpts,paths.slice(skip,skip+50).map(path=>({path,listing:true})));
    }
    const expected=[];
    for (const path of paths) {
      const lines=library[path].split('\n');
      for (const [index,line] of lines.entries()) {
        if (line.toLowerCase().includes('class ')) expected.push({path,start_line:index+1,end_line:index+1,
                                                                  source_revision:hash(library[path])});
        if (expected.length===100) break;
      }
      if (expected.length===100) break;
    }
    assert.equal(expected.length,100);
    for (const skip of [0,50]) {
      ws.call('search_repo',{query:'ClAsS ',prefix,skip},{source});
      assert.deepEqual(receipt.excerpts,expected.slice(skip,skip+50));
    }
  }
});
