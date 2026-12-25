import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempDisposable, writeFile, mkdir, readFile} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {fileURLToPath} from 'node:url';
import {promisify} from 'node:util';
import {execFile} from 'node:child_process';
import {PassThrough} from 'node:stream';
import {chooseMaps,entryPoints,findMap,refreshMaps} from './maps.mjs';
import {execute} from './run.mjs';

const exec=promisify(execFile);
const tree=paths=>new Map(paths.map(p=>[p,Buffer.from('original')]));
const brief={confirmed:true,model:'fake',effort:'medium',repo:'fixture',request:'Move the total.',
  checks:[['node','check.js']],cases:['The total is visible.'],retries:1};

test('run and arena surface the unanswered question before starting Codex',async()=>{
  await using tmp=await mkdtempDisposable(join(tmpdir(),'orchestra-ask-'));
  await exec('git',['init','-q'],{cwd:tmp.path,windowsHide:true});
  await mkdir(join(tmp.path,'vendor'));
  await writeFile(join(tmp.path,'vendor','DIRECTORY.md'),'foreign map');
  await writeFile(join(tmp.path,'AGENTS.md'),'ordinary project rules');
  const input=join(tmp.path,'brief.json');
  await writeFile(input,JSON.stringify({...brief,repo:tmp.path}));
  const cli=fileURLToPath(new URL('../orchestra.mjs',import.meta.url));
  for(const mode of ['run','/arena']){
    await assert.rejects(exec(process.execPath,[cli,mode,input],{windowsHide:true}),e=>{
      assert.equal(e.code,3);
      assert.equal(JSON.parse(e.stdout).phase,'awaiting-map-choice');
      assert.match(JSON.parse(e.stdout).question,/subagent.*before Research/);
      assert.doesNotMatch(e.stderr,/Run directory/);
      return true;
    });
  }
  assert.equal((await readFile(input,'utf8')),JSON.stringify({...brief,repo:tmp.path}));
});

test('map creation requires its own answer and accepts nested maps without asking',async()=>{
  const files=tree(['AGENTS.md','vendor/DIRECTORY.md','test_workflow/experiment_2/progressive/repo/lib/DIRECTORY.md']);
  assert.equal(findMap(files),undefined);
  assert.equal(await chooseMaps({...brief},files,{}),false);
  await assert.rejects(chooseMaps({directoryMaps:'false'},files),/true or false/);
  for(const [line,result] of [['yes',true],['n',false],['',false]]){
    const b={...brief},io=new PassThrough();
    io.isTTY=true;
    const wait=chooseMaps(b,files,io,new PassThrough());
    io.end(line+'\n');
    assert.equal(await wait,true);
    assert.equal(b.directoryMaps,result);
  }
  files.set('src/DIRECTORY.md',Buffer.from('custom index'));
  assert.equal(await chooseMaps({...brief},files,{}),true);
});

test('generated maps follow moves, quote paths and preserve authored notes',()=>{
  const files=tree(['main.js','src/a(1) #.js','docs/DIRECTORY.md','docs/note','vendor/x','.env','dist/file']);
  refreshMaps(files,entryPoints(files,{entryPoints:['main.js']}));
  const root=files.get('DIRECTORY.md');
  assert.match(root.toString(),/Start at .*main\.js/);
  assert.match(root.toString(),/src\/DIRECTORY\.md/);
  assert.doesNotMatch(root.toString(),/(\.env|vendor|dist|a\(1\))/);
  assert.match(files.get('src/DIRECTORY.md').toString(),/a%281%29%20%23\.js/);
  assert.equal(files.get('docs/DIRECTORY.md').toString(),'original');
  refreshMaps(files);
  assert.equal(files.get('DIRECTORY.md'),root);
  files.set('DIRECTORY.md',Buffer.from('My notes\n'+root+'Footer\n'));
  files.delete('main.js');
  files.delete('src/a(1) #.js');
  files.set('lib/renamed.js',Buffer.from('ok'));
  refreshMaps(files);
  assert.ok(!files.has('src/DIRECTORY.md'));
  assert.match(files.get('lib/DIRECTORY.md').toString(),/renamed\.js/);
  const text=files.get('DIRECTORY.md').toString();
  assert.match(text,/^My notes\n/);
  assert.match(text,/Footer\n$/);
  assert.doesNotMatch(text,/main\.js|src\//);
  assert.throws(()=>entryPoints(files,{entryPoints:['../outside']}),/invalid/);
  files.set('DIRECTORY.md',Buffer.from('<!-- orchestra:directory -->'));
  assert.throws(()=>refreshMaps(files),/markers/);
});

test('nested maps refresh without creating a root or touching a manual guide',()=>{
  const files=tree(['src/old.js']);
  refreshMaps(files,[]);
  files.set('DIRECTORY.md',Buffer.from('Use the <!-- orchestra:directory --> marker only in generated maps.'));
  files.set('other/api.js',Buffer.from('other'));
  files.delete('src/old.js');
  files.set('src/deep/new.js',Buffer.from('new'));
  const manual=files.get('DIRECTORY.md');
  refreshMaps(files);
  assert.equal(files.get('DIRECTORY.md'),manual);
  assert.equal(files.has('other/DIRECTORY.md'),false);
  assert.match(files.get('src/DIRECTORY.md').toString(),/deep\/DIRECTORY/);
  assert.doesNotMatch(files.get('src/DIRECTORY.md').toString(),/old\.js/);
  assert.match(files.get('src/deep/DIRECTORY.md').toString(),/new\.js/);
  files.delete('DIRECTORY.md');
  refreshMaps(files);
  assert.doesNotMatch(files.get('src/DIRECTORY.md').toString(),/\[Up\]/);
  assert.equal(files.has('DIRECTORY.md'),false);
});

test('unreadable maps and mismatched markers fail safely',()=>{
  for(const bytes of [Buffer.from([255]),Buffer.from('map\0'),Buffer.from('<!-- /orchestra:directory -->')]){
    const files=new Map([['DIRECTORY.md',bytes]]);
    assert.throws(()=>findMap(files),/Unreadable|markers/);
    assert.equal(files.get('DIRECTORY.md'),bytes);
  }
  assert.equal(findMap(new Map([['DIRECTORY.md',Buffer.from('  ')]])),undefined);
});

function project({choice=true,noop=false,interrupt=false,existing=false,assignMap=false,repair=false}={}) {
  const source=tree(['src/total.js','AGENTS.md']);
  if(existing)refreshMaps(source,['src/total.js']);
  const state={brief:existing?brief:{...brief,directoryMaps:choice}};
  const roles=[], checks=[], deliveries=[];
  let saved=state;
  const record={save:s=>{saved=structuredClone(s)},event:e=>{if(e.role)roles.push(e.role)},
    check:r=>checks.push(r),deliver:b=>deliveries.push(b.toString())};
  const client={async run({call,tools,instructions}){
    const role=roles.at(-1);
    if(role==='mapper'){
      assert.deepEqual(tools.map(t=>t.name),['list_files','search_repo','read_file']);
      await assert.rejects(call('write_file',{path:'AGENTS.md',content:'changed'}));
      return JSON.stringify({entryPoints:['src/total.js']});
    }
    if(role==='research'){
      if(interrupt){interrupt=false;throw Error('interrupted')}
      if(choice){
        assert.match(instructions,/DIRECTORY.md/);
        assert.match(await call('read_file',{path:'src/DIRECTORY.md'}),/total.js/);
      }else assert.doesNotMatch(instructions,/Directory maps/);
      return 'found';
    }
    if(role==='plan'){
      if(choice)assert.match(instructions,/Assign affected hand-written/);
      return JSON.stringify({contract:'Move the total',assumption:'same caller',options:[],
        tasks:[{id:'move',goal:'move',writes:assignMap?['DIRECTORY.md']:['src/total.js','dst/amount.js','dst/extra.js'],cases:[0],checks:[0],after:[]}]});
    }
    if(role==='build-move'){
      if(!noop){
        await call('delete_file',{path:'src/total.js'});
        await call('write_file',{path:'dst/amount.js',content:'done'});
      }
      return JSON.stringify({status:'complete',summary:'done'});
    }
    if(role==='fix-move'){
      await call('write_file',{path:'dst/extra.js',content:'fixed'});
      return JSON.stringify({status:'complete',summary:'added dependency'});
    }
    assert.equal(role,'verify');
    if(repair && !roles.includes('fix-move'))return JSON.stringify({status:'fix',owner:'move',finding:'Missing dependency',
      cases:[{id:0,status:'fail',evidence:'the dependency is missing'}]});
    await call('read_original',{path:'src/total.js'});
    await call('read_file',{path:'dst/amount.js'});
    if(existing){
      await call('read_original',{path:'src/DIRECTORY.md'});
      await call('read_original',{path:'DIRECTORY.md'});
    }
    if(choice){
      assert.match(await call('read_file',{path:'DIRECTORY.md'}),/dst\/DIRECTORY/);
      assert.match(await call('read_file',{path:'dst/DIRECTORY.md'}),/amount.js/);
      if(repair){
        assert.match(await call('read_file',{path:'dst/DIRECTORY.md'}),/extra.js/);
        await call('read_file',{path:'dst/extra.js'});
      }
    }
    return JSON.stringify({status:'pass',cases:[{id:0,status:'pass',evidence:'checked total'}]});
  }};
  return {roles,checks,deliveries,source,run:()=>execute({state:structuredClone(saved),record,client,
    signal:new AbortController().signal,read:async()=>new Map(source),check:async()=>({code:0,output:'ok'})})};
}

test('one approved mapper survives restart and the patch contains the verified final map',async()=>{
  const p=project({interrupt:true});
  await assert.rejects(p.run(),/interrupted/);
  const s=await p.run();
  assert.equal(s.phase,'delivered');
  assert.deepEqual(p.roles,['mapper','research','research','plan','build-move','verify']);
  assert.equal(s.revision,p.checks.find(c=>c.stage==='integrated').revision);
  assert.match(p.deliveries[0],/dst\/DIRECTORY\.md/);
  assert.doesNotMatch(p.deliveries[0],/src\/DIRECTORY\.md|diff --git .*AGENTS\.md/);
  assert.deepEqual([...p.source.keys()],['src/total.js','AGENTS.md']);
});

test('a decline skips the helper and preserves the unmapped workflow',async()=>{
  const p=project({choice:false});
  assert.equal((await p.run()).phase,'delivered');
  assert.deepEqual(p.roles,['research','plan','build-move','verify']);
  assert.doesNotMatch(p.deliveries[0],/DIRECTORY/);
});

test('setup alone cannot count as implementation',async()=>{
  const p=project({noop:true});
  assert.equal((await p.run()).phase,'blocked');
  assert.equal(p.deliveries.length,0);
});

test('existing maps update on an ordinary run without another helper',async()=>{
  const p=project({existing:true});
  assert.equal((await p.run()).phase,'delivered');
  assert.deepEqual(p.roles,['research','plan','build-move','verify']);
  assert.match(p.deliveries[0],/--- a\/src\/DIRECTORY.md/);
  assert.match(p.deliveries[0],/\+\+\+ b\/dst\/DIRECTORY.md/);
  assert.ok(p.source.has('src/DIRECTORY.md'));
});

test('a builder cannot take ownership of an automatic index',async()=>{
  const p=project({existing:true,assignMap:true});
  const state=await p.run();
  assert.equal(state.phase,'blocked');
  assert.match(state.reason,/generated map/);
  assert.deepEqual(p.roles,['research','plan']);
});

test('the repair and its updated links are verified together',async()=>{
  const p=project({repair:true});
  const state=await p.run();
  assert.equal(state.phase,'delivered');
  assert.equal(state.repairs,1);
  assert.match(p.deliveries[0],/\[extra\.js\]\(extra\.js\)/);
  assert.equal(state.revision,p.checks.at(-1).revision);
});
