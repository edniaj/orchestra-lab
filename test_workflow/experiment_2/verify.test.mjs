// Test the actual capabilities and packet strings, without starting Codex.
import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,realpathSync,rmSync,readdirSync} from 'node:fs';
import {basename,dirname,join} from 'node:path';
import {tmpdir} from 'node:os';
import {assignments,inputs,read,protectedModules} from './protocol.mjs';
import {openWorkspace,root,tree,digest} from './workspace.mjs';
import {auditPacket,pressure} from './run.mjs';
import {deliver} from './team.mjs';

const rows=assignments(), plain=rows[0], data=inputs(plain);

function scratch(t) {
  const base=realpathSync(tmpdir());
  const dir=mkdtempSync(join(base,'release-fixture-'));
  t.after(()=>{
    const abs=realpathSync(dir);
    assert.equal(dirname(abs),base);
    assert.equal(abs,dir);
    assert.match(basename(abs),/^release-fixture-[a-zA-Z0-9]+$/);
    rmSync(abs,{recursive:true});
  });
  return dir;
}

test('Every scored setup has an effort, compaction, guidance and Codex counterpart',()=>{
  const scored=rows.filter(r=>r.cohort==='held_out');
  assert.equal(scored.length,96);
  assert.equal(rows.length,100);
  const v15=scored.filter(r=>r.method==='v15');
  assert.equal(v15.length,16);
  for(const r of v15){
    assert.ok(scored.some(p=>p.block===r.block && p.method==='v1'));
    assert.equal(inputs(r).research,read(join(root,'../v1_5/research.md')));
  }
  for(const r of scored) {
    for(const [link,difference] of [['other_effort_id','effort'],['other_setup_id','repo_setup'],['other_compaction_id','compaction']]) {
      const peer=scored.find(p=>p.attempt_id===r[link]);
      assert.equal(peer[link],r.attempt_id);
      for(const name of ['mission','effort','repo_setup','compaction','method']){
        assert.equal(peer[name]!==r[name],difference===name);
      }
    }
    for(const name of ['baseline_id','same_setup_codex_id']){
      const c=scored.find(p=>p.attempt_id===r[name]);
      assert.equal(c.method,'codex');
      assert.equal(c.repo_setup,name==='baseline_id'?'original':r.repo_setup);
      for(const k of ['effort','mission','compaction'])assert.equal(c[k],r[k]);
    }
  }
  for(const cohort of ['held_out','calibration']){
    const group=rows.filter(r=>r.cohort===cohort);
    assert.equal(read(join(root,cohort+'.csv')),[Object.keys(group[0]),...group.map(Object.values)]
      .map(a=>a.join(',')).join('\n')+'\n');
  }
});

test('Only public product material enters the application and the map stays opt-in',()=>{
  for(const mission of Object.keys(protectedModules)){
    const project=tree(join(root,'cases',mission,'project'));
    assert.ok(project.size>0);
    for(const [name,b] of project){
      assert.ok(name.includes('/'));
      assert.doesNotMatch(name,/(^|\/)(?:scenario\.md|AGENTS\.md|briefs|hidden|reference|guides)(?:\/|$)/i);
      assert.doesNotMatch(b.toString(),/\bSCENARIO\.md\b|test_workflow\/|acceptance_suite\.acceptance/i);
    }
    const w=openWorkspace({project,protectedModules:protectedModules[mission]});
    for (const name of ['AGENTS.md','SCENARIO.md','README.md','hidden/acceptance.py','briefs/2.md'])
      assert.equal(w.get(name),undefined);
    for (const name of ['settings.py','__init__.py','tests.py',...protectedModules[mission]])
      assert.throws(()=>w.call('write_file',{path:'pilotapp/'+name,content:'# tamper'},{write:true}));
  }
  for(const name of ['SCENARIO.md','README.md','docs/SCENARIO.md','evidence/AGENTS.md']) {
    const project=new Map(data.project).set(name,Buffer.from('fake hint'));
    assert.throws(()=>openWorkspace({...data,project}));
  }
});

test('All 100 assignment packets withhold future briefs. Unassisted Codex gets no research directions',async t=>{
  const dst=scratch(t);
  const seen=new Map();
  const templates=new Map();
  for(const r of rows){
    const i=inputs(r),ws=openWorkspace(i);
    const key=r.mission;
    const common=digest(i.project)+i.briefs.join('\n')+i.delivery;
    if(seen.has(key))assert.equal(common,seen.get(key));
    seen.set(key,common);
    const dir=mkdtempSync(join(dst,'run-'));
    const events=[];
    const telemetry={start(){},end(){},event(kind,payload){events.push([kind,payload]);},stage(){}};
    const transport={async run(packet){
      auditPacket(packet,r,i);
      const {call,prompt,instructions,tools,workerId}=packet;
      assert.equal(instructions.includes('Repository instructions from AGENTS.md'),r.repo_setup==='guided');
      assert.equal(Boolean(ws.get('AGENTS.md')),r.repo_setup==='guided');
      assert.ok(prompt.includes(i.briefs[0]));
      if(r.method==='codex')assert.equal(prompt,'Request 1\n'+i.briefs[0]+'\n\n'+i.delivery);
      if(r.method==='v15')assert.equal(prompt,'Request 1\n'+i.briefs[0]+'\n\n'+i.delivery+'\n\n'+i.research);
      for(const future of i.briefs.slice(1))assert.ok(!JSON.stringify({prompt,instructions,tools}).includes(future));
      const match=[key,r.repo_setup,r.method,workerId].join('/');
      const template=JSON.stringify({prompt,instructions,tools});
      if(templates.has(match))assert.equal(templates.get(match),template);
      templates.set(match,template);
      if(workerId==='lead-research'){
        assert.ok(!tools.some(x=>x.name==='next_request'));
        await call('save_note',{kind:'research',content:'report'});
        return 'ready';
      }
      const path='pilotapp/test_smoke_change.py';
      await call('save_note',{kind:'design',content:'design'});
      await call('write_file',{path,content:'# marker'});
      for(let n=1;n<=3;n++){
        const before=await call('requests');
        assert.ok(!before.includes(i.briefs[n]));
        const release=await call('next_request',{summary:'checkpoint'});
        assert.ok(release.includes(i.briefs[n]));
        assert.equal(ws.get(path),'# marker');
      }
      return 'final';
    }};
    const result=await deliver({row:r,...i,workspace:ws,transport,telemetry,dir,
      runChecks:()=>{throw Error('No external calls')},signal:new AbortController().signal,revision:ws.revision()});
    assert.equal(result.requests_seen,4);
    assert.equal(result.submitted,true);
    assert.equal(events.filter(([name])=>name==='handoff').length,r.method==='dex'?1:0);
    assert.equal(events.filter(([name])=>name==='milestone').length,3);
    assert.equal(readdirSync(dir).filter(p=>p.endsWith('-input.json')).length,r.method==='dex'?2:1);
  }
});

test('Visible tests include parent and private helper edits, while integration uses only the helper diff',()=>{
  const ws=openWorkspace(data);
  const put=(w,path,content)=>w.call('write_file',{path:'pilotapp/'+path,content},{write:true});
  put(ws,'one.py','a=0');
  const builder=ws.fork();
  put(builder,'two.py','b=2');
  assert.deepEqual(builder.fork().changesFromBaseline().map(c=>c.after),['a=0','b=2']);
  assert.deepEqual(builder.diff().map(c=>c.after),['b=2']);
  assert.equal(ws.get('pilotapp/two.py'),undefined);
  put(ws,'one.py','a=1');
  ws.merge(builder);
  assert.deepEqual(ws.fork().changesFromBaseline().map(c=>c.after),['a=1','b=2']);
  assert.deepEqual(ws.changesFromBaseline(),ws.diff());
  const other=ws.fork();
  put(other,'one.py','a=3');put(ws,'one.py','a=4');
  assert.throws(()=>ws.merge(other));
  assert.equal(ws.get('pilotapp/one.py'),'a=4');
});

test('Only repeated high readings by the lead count for calibration',()=>{
  const usage=(tokens,worker_id='main')=>({type:'usage',worker_id,input_tokens:tokens,window_tokens:100});
  const coverage=[1,2,3,4].map(ordinal=>({type:ordinal===4?'submission':'milestone',ordinal,checked:true,changed:true}));
  const history=[...coverage,{type:'worker_start',worker_id:'main',role:'lead'},usage(99,'helper'),usage(50),usage(30),usage(31),usage(33)];
  assert.equal(pressure(history).meets,false);
  assert.equal(pressure([...history,usage(31)]).meets,true);
  assert.equal(pressure([...history,usage(31)]).peak,.5);
  assert.equal(pressure([...history.slice(1),usage(31)]).meets,false);
});

test('Helpers inherit the current revision, visible checks include their edits, and the lead checks the integrated release',async t=>{
  const ws=openWorkspace(data),dir=scratch(t);
  const stream=[],snapshotCounts=[];
  const telemetry={start(){},end(){},source(){},stage(){},event(name,event){stream.push({name,...event});}};
  const transport={async run(packet){
    const {call,workerId}=packet;
    auditPacket(packet,plain,data);
    if(workerId.startsWith('helper-')){
      assert.ok(packet.instructions.includes(ws.revision()));
      await call('write_file',{path:'pilotapp/contribution.py',content:'price = 1'});
      await call('run_checks');
      return 'helper done';
    }
    await call('save_note',{kind:'design',content:'test edit'});
    await call('write_file',{path:'pilotapp/test_new.py',content:'# smoke'});
    const report=JSON.parse(await call('assign_helpers',{jobs:[{role:'builder',assignment:'Add a file'}]}));
    assert.equal(report[0].report,'helper done');
    assert.equal(ws.get('pilotapp/contribution.py'),undefined);
    await call('integrate',{worker_id:report[0].worker_id});
    for(let n=1;n<=4;n++){
      await call('write_file',{path:'pilotapp/edition.py',content:'edition = '+n});
      await call('run_checks');
      if(n<4)await call('next_request',{summary:'saved'});
    }
    return 'release';
  }};
  const runChecks=async snapshot=>{snapshotCounts.push(snapshot.changesFromBaseline().length);return 'test double';};
  const result=await deliver({row:plain,...data,workspace:ws,transport,telemetry,dir,
    runChecks,signal:new AbortController().signal});
  assert.equal(result.submitted,true);
  assert.deepEqual(snapshotCounts,[2,3,3,3,3]);
  const stages=stream.filter(e=>['milestone','submission'].includes(e.name));
  assert.deepEqual(stages.map(s=>s.ordinal),[1,2,3,4]);
  assert.ok(stages.every(e=>e.changed&&e.checked));
});
