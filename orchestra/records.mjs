import {appendFileSync,mkdirSync,mkdtempSync,readFileSync,realpathSync,renameSync,unlinkSync,writeFileSync} from 'node:fs';
import {join,relative,isAbsolute,resolve,sep,dirname,basename} from 'node:path';
import {homedir} from 'node:os';
import {randomUUID,createHash} from 'node:crypto';
import {requireThat} from './contract.mjs';
import {groups,source} from './notes.mjs';

const sum = data=>createHash('sha256').update(data).digest('hex');
function write(dir,name,data) {
  const tmp = join(dir,'.'+randomUUID());
  writeFileSync(tmp,data,{flag:'wx',mode:0o600,flush:true});
  renameSync(tmp,join(dir,name));
}

function physical(path) {
  try {return realpathSync.native(path)}
  catch (e) {
    if (e.code !== 'ENOENT' || path === dirname(path)) throw e;
    return join(physical(dirname(path)),basename(path));
  }
}
function outside(repo,root) {
  const rel = relative(physical(resolve(repo)),physical(resolve(root)));
  requireThat(isAbsolute(rel) || rel==='..' || rel.startsWith('..'+sep),'Keep run evidence outside the target repository');
}

export function createRun(brief,root=join(homedir(),'.orchestra','runs')) {
  outside(brief.repo,root);
  mkdirSync(root,{recursive:true,mode:0o700});
  outside(brief.repo,root);
  const dir = mkdtempSync(join(root,'run-'));
  const state = {version:1,brief,phase:'ready',sources:Object.fromEntries(Object.entries(groups)
    .map(([stage,keys])=>[stage,keys.map(source)]))};
  write(dir,'state.json',JSON.stringify(state,null,2));
  return dir;
}

export function readState(dir) {
  const state = JSON.parse(readFileSync(join(dir,'state.json'),'utf8'));
  requireThat(state.version===1,'Unrecognized checkpoint');
  if (state.phase==='delivered') {
    requireThat(state.patch===sum(readFileSync(join(dir,'changes.patch'))),'Delivered patch changed');
  }
  return state;
}

export function summary(s) {
  return {phase:s.phase,reason:s.reason,source:s.base,revision:s.revision,
    changed:s.changes?.map(([p])=>p),contract:s.plan?.contract,skills:s.brief.skills,arena:s.plan?.arena,
    completedWaves:s.wave,repairs:s.repairs,
    checks:s.results?.map(({id,code})=>({id,code})),review:s.review,
    patch:s.phase==='delivered'?'changes.patch':undefined};
}

// evals/trace. Keep commands, results and revision IDs on disk, out of the next thread.
export function recording(dir,progress=()=>{}) {
  const lock = join(resolve(dir),'active');
  writeFileSync(lock,String(process.pid),{flag:'wx',mode:0o600});
  // The patch can hit disk just before a crash prevents the delivery receipt.
  try {
    if(readState(dir).phase!=='delivered'){
      try{renameSync(join(dir,'changes.patch'),join(dir,'unconfirmed-'+randomUUID()+'.patch'));}
      catch(error){if(error.code!=='ENOENT')throw error;}
    }
  }catch(error){unlinkSync(lock);throw error;}
  let pending;
  const session = randomUUID();
  const append = (name,row)=>appendFileSync(join(dir,name),JSON.stringify(
    {session,time:new Date().toISOString(),...row})+'\n',{mode:0o600});
  const event = row=>append('events.jsonl',row);
  return {
    event,
    check:row=>append('checks.jsonl',row),
    deliver(buffer) { pending=buffer; },
    save(state) {
      if (state.phase==='delivered') {
        state.patch=sum(pending);
        write(dir,'changes.patch',pending);
      }
      write(dir,'state.json',JSON.stringify(state,null,2));
      event({phase:state.phase,revision:state.revision,wave:state.wave});
      progress(state.phase);
    },
    close() { unlinkSync(lock); },
  };
}
