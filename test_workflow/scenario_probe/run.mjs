// Experiment 1 diagnostic. Only the agent-visible SCENARIO.md changes.
// Each process has its own clone, app server, clock, helpers and usage meter.
import {execFileSync,spawn} from 'node:child_process';
import {existsSync,mkdirSync,writeFileSync,readdirSync} from 'node:fs';
import {resolve,join,relative,sep,isAbsolute} from 'node:path';
import {pathToFileURL} from 'node:url';
import {parseArgs} from 'node:util';
import assert from 'node:assert/strict';
import {read,json,write,hash,root,inputs,requireControls,protocol} from '../runner/evaluator.mjs';

const {values:v}=parseArgs({options:{base:{type:'string'},codex:{type:'string'},
    live:{type:'boolean'},child:{type:'string'}}});
assert(process.platform==='win32' && v.base && v.codex,'Expected the original Windows driver and CLI');
const base=resolve(v.base), controls=join(base,'controls3'), python=join(base,'judge.exe');
const folder=join(base,'evidence','blank1');
const rel=relative(resolve(root,'..'),folder);
assert(isAbsolute(rel)||rel.startsWith('..'+sep));
const n=Number(process.env.GIT_CONFIG_COUNT||0);
process.env.GIT_CONFIG_COUNT=String(n+1);
process.env['GIT_CONFIG_KEY_'+n]='core.longpaths';
process.env['GIT_CONFIG_VALUE_'+n]='true';
const version=p=>execFileSync(p,['--version'],{encoding:'utf8',windowsHide:true}).trim();
const rows=protocol().filter(r=>r.method==='codex'&&r.repo_setup==='original'&&r.mission!=='M4');
const ids=['B15','B07','B01','B14','B09','B10'];
assert.deepEqual(rows.map(r=>r.block).sort(),ids.slice().sort());
const reference=join(base,'evidence','wave2','B15-codex');
const baseline=json(join(reference,readdirSync(reference,{withFileTypes:true}).find(f=>f.isDirectory()).name,'manifest.json'));
assert.equal(version(v.codex),baseline.cli);
assert.equal(version(python),baseline.python);
assert.equal(process.version,baseline.node);
for(const file of ['isolation-default.json','isolation-18500.json']){
  const x=json(join(base,file));
  assert(x.isolated_dynamic_tools && x.ephemeral && x.parentless && !x.network_access &&
         !x.inherited_instruction_count && !x.environment_count);
}
for(const row of rows){
  assert.equal(inputs(row).research,'');
  requireControls(controls,row.mission,baseline.image);
}
// Build two private modules by applying one exact edit to the text-file map.
// Searches, direct reads, and inherited snapshots all use the same blank text.
// The trusted evaluator still checks its own unmodified fixture and test hashes.
const src=read(join(root,'runner','workspace.mjs'));
const marker='  return new Workspace({ root, head, files, appPaths, protectedPaths });';
assert.equal(src.split(marker).length,2);
const overlay=src.replace(marker,"  files.set('SCENARIO.md', '');\n"+marker);
const frozen=read(join(root,'runner','run.mjs'));
const lead=frozen.slice(0,frozen.indexOf('\nfunction comparisons('));
assert(lead.includes('async function attempt(') && lead.includes("from './workspace.mjs'"));
const runner=lead.replace("from './workspace.mjs'","from './view.mjs'")
  .replaceAll("from './", "from '"+pathToFileURL(join(root,'runner')).href+"/")
  .replace(pathToFileURL(join(root,'runner')).href+"/view.mjs","./view.mjs")+'\nexport {attempt};\n';
const files={'view.mjs':overlay,'one.mjs':runner,'SCENARIO.md':''};
const readView=join(folder,'view.mjs');
const target=join(folder,'one.mjs');
if(!v.live){
  assert(!v.child);
  console.log('Checked frozen M1-M3 controls, both isolation receipts, CLI, Node, and six condition IDs. No model call.');
} else if(v.child){
  const original=rows.find(r=>r.block===v.child);
  assert(original);
  for(const [f,s] of Object.entries(files)) assert.equal(read(join(folder,f)),s);
  const known=existsSync(join(base,'evidence','wave2',original.attempt_id));
  const id=original.block+'-blank';
  const row={...original,attempt_id:id,workflow:'Plain Codex (empty scenario)',position:'diagnostic',
    baseline_id:known?original.attempt_id:'',same_setup_codex_id:known?original.attempt_id:''};
  const out=join(folder,id);
  mkdirSync(out);
  const hashes=requireControls(controls,row.mission,baseline.image);
  write(join(out,'followup.json'),{row,original,originalHashes:hashes,paired:known,
    change:'Zero bytes in the agent workspace for SCENARIO.md. Original evaluator fixture unchanged.',
    visible_hash:hash(''),control_hash:hash(read(join(root,'cases',row.mission,'project','SCENARIO.md'))),
    driver:hash(runner),view:hash(overlay),launcher:hash(read(import.meta.filename))});
  const {attempt}=await import(pathToFileURL(target));
  const result=await attempt(row,{out,model:baseline.model,effort:baseline.effort,
    python,codex:v.codex,image:baseline.image},hashes);
  console.log(id,result.status,result.run_id);
  if(result.protocol_deviation||result.status==='infrastructure_failure')process.exitCode=1;
} else {
  mkdirSync(folder);
  for(const [f,s] of Object.entries(files)) writeFileSync(join(folder,f),s,{flag:'wx'});
  const {openWorkspace}=await import(pathToFileURL(readView));
  const test=openWorkspace({checkout:join(reference,baseline.run_id,'project'),mission:'M3'});
  for(const ws of [test,test.fork()]){
    assert.equal(ws.get('SCENARIO.md'),'');
    assert.equal(ws.call('read_file',{path:'SCENARIO.md'}),'No lines at that range.');
    assert.equal(ws.call('search_repo',{prefix:'SCENARIO.md',query:'catalog'}),'No matches.');
    assert.equal(ws.get('AGENTS.md'),undefined);
  }
  const queue=ids.slice();
  let stop=false;
  async function lane(){
    while(!stop && queue.length){
      const block=queue.shift();
      console.log(new Date().toISOString(),block,'start');
      const child=spawn(process.execPath,[import.meta.filename,'--live','--base',base,'--codex',v.codex,'--child',block],
        {windowsHide:true,stdio:['ignore','inherit','inherit']});
      const code=await new Promise((done,fail)=>{child.once('error',fail);child.once('exit',done)});
      if(code!==0) stop=true;
    }
  }
  await Promise.all(Array.from({length:4},lane));
  if(stop)throw Error('Investigate the failed diagnostic before launching any remaining cells.');
}
