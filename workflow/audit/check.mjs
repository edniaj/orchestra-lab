// Offline. No benchmark submissions, paid calls, app configuration or checkbox changes.
import assert from 'node:assert/strict';
import {spawnSync} from 'node:child_process';
import {readFileSync,readdirSync} from 'node:fs';
import {mkdtempDisposable} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join,resolve} from 'node:path';
import {groups,source} from '../../orchestra/notes.mjs';
import {materializePlugin} from '../../test_workflow/full_stack/claude-pack.mjs';
const cwd=resolve(import.meta.dirname,'../..');
const files = dir=>readdirSync(join(cwd,dir)).filter(f=>f.endsWith('.test.mjs')&&f!=='live.test.mjs').map(f=>dir+'/'+f);
function check(...args) {
  const r=spawnSync(process.execPath,args,{cwd,windowsHide:true,env:{...process.env,ORCHESTRA_LIVE:'0',FULL_STACK_REPLAY:'0'},stdio:'inherit'});
  if (r.error) throw r.error;
  assert.equal(r.status,0,'Failed '+args.join(' '));
}
const read=file=>readFileSync(join(import.meta.dirname,file),'utf8');
const registry=new Set(Object.values(groups).flat());
const upstream=readdirSync(import.meta.dirname).filter(p=>p.startsWith('upstream-')).map(read).join('\n');
const crosswalk=read('principles.md');
const missing=[];
for(const key of registry){
  assert.ok(crosswalk.includes(source(key).url),'Missing from crosswalk '+key);
  if(!upstream.includes(key))missing.push(key);
}
assert.deepEqual(missing,[],'Needs a primary-source audit or identification as a local example');
console.log('References checked for '+registry.size+' chapters');
check('workflow/audit/skills.mjs');
{
  await using tmp=await mkdtempDisposable(join(tmpdir(),'orchestra-audit-'));
  await materializePlugin(join(tmp.path,'pstack'));
  console.log('Official Claude plugin files matched the pinned tree.');
}
if(process.platform==='win32' && process.env.ORCHESTRA_LAB_HOST==='1')check('test_workflow/full_stack/build_manifest.mjs','--check');
check('--test','--test-reporter=spec',...files('orchestra'),...files('test_workflow/full_stack'),'verify/research.test.mjs','verify/board-server.test.mjs');
