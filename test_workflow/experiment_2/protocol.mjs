// Assignment construction only. Importing this file cannot start a model session.
import { readFileSync, writeFileSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { pathToFileURL } from 'node:url';
import { digest, hash, pin, root, tree } from './workspace.mjs';

export const read = file => readFileSync(file, 'utf8');
export const methods = ['codex','v1','v15','ryan','pstack','dex'];
export const efforts = ['medium','high'];
export const modes = ['default_compaction','early_compaction'];
export const setups = ['original','guided'];
export const held = ['R1','R2'];
export const limits = {input:24000000, output:120000, wall_ms:7200000, concurrent_helpers:3};
export const gate = {minimum_peak:.40,minimum_repeated:.30,minimum_requests:5,replicates:2};
export const protectedModules = {C1:['courier.py'], R1:[], R2:['models.py','gateway.py'], R3:['models.py','depot.py']};
const methodName = {codex:'Codex',v1:'V1',v15:'V1.5',ryan:'Ryan',pstack:'pstack',dex:'Dex'};

function row(mission,effort,repo_setup,compaction,method,block,replicate='') {
  const calibration=mission==='C1';
  function id({m=method,s=repo_setup,e=effort,c=compaction}={}) {
    return [mission,e,s,c.split('_')[0],m,replicate].filter(Boolean).join('-');
  }
  return {
    attempt_id:id(),block,mission,effort,repo_setup,compaction,method,workflow_id:method,
    workflow:methodName[method]+(repo_setup==='guided'?' with Guidance':''),
    cohort:calibration?'calibration':'held_out',replicate,
    baseline_id:id({m:'codex',s:'original'}),same_setup_codex_id:id({m:'codex'}),
    other_effort_id:id({e:effort==='high'?'medium':'high'}),
    other_compaction_id:calibration?'':id({c:modes.find(x=>x!==compaction)}),
    other_setup_id:calibration?'':id({s:setups.find(x=>x!==repo_setup)}),
  };
}

export function assignments() {
  const rows=[];
  for (let n=1;n<=gate.replicates;n++) {
    const order=n%2?efforts:[...efforts].reverse();
    for(const e of order) rows.push(row('C1',e,'original',modes[0],'codex','cal-'+n,n));
  }
  // Rotate methods within each block, reverse effort order in the paired mission.
  let k=0;
  for(const mission of held) for(const setup of setups) for(const mode of modes){
    const order=((Math.floor(k/2)+held.indexOf(mission))%2) ? [...efforts].reverse() : efforts;
    for(const effort of order) {
      const block='L'+String(++k).padStart(2,'0');
      const rotation=(k-1)%methods.length;
      const m=[...methods.slice(rotation),...methods.slice(0,rotation)];
      for(const method of (mission==='R1'?m:m.reverse())) {
        rows.push(row(mission,effort,setup,mode,method,block));
      }
    }
  }
  if(new Set(rows.map(r=>r.attempt_id)).size!==rows.length) throw Error('Duplicate assignment');
  return rows;
}

export function inputs(r){
  const folder=join(root,'cases',r.mission);
  const project=tree(join(folder,'project'));
  const overlay=r.repo_setup==='guided'?tree(join(root,'maps',r.mission)):new Map();
  const briefs=[1,2,3,4].map(i=>read(join(folder,'briefs',i+'.md')).trim());
  const delivery=read(join(root,'../delivery.md'));
  const research=r.method==='codex'?'':read(r.method==='v15'
    ?join(root,'../v1_5/research.md'):join(root,'../research',r.method+'.md'));
  if(briefs.some(b=>!b || b.length>1200 || /scenario\.md|pilotapp\/|AGENTS\.md|\btest_\w+\.py/i.test(b)))
    throw Error('Check owner briefs for technical hints');
  if(overlay.size && [...overlay.keys()].some(k=>k!=='AGENTS.md'&&!/^guides\/[\w-]+\.md$/.test(k)))
    throw Error('Unexpected map contents');
  return {project,overlay,briefs,delivery,research,protectedModules:protectedModules[r.mission]};
}

export function fingerprints(r) {
  const folder=join(root,'cases',r.mission);
  const i=inputs(r);
  const code=['protocol.mjs','workspace.mjs','team.mjs','run.mjs','judge.py','windows_runtime.py','local_check.py',
              '../runner/transport.mjs','../runner/telemetry.mjs','../cases/fixture.py','../cases/_results.py'];
  return {pin,fixture:digest(i.project),briefs:i.briefs.map(hash),delivery:hash(i.delivery),
    research:hash(i.research),map:digest(i.overlay),hidden:digest(tree(join(folder,'hidden'))),
    reference:digest(tree(join(folder,'reference'))),runner:digest(code.map(f=>[f,readFileSync(join(root,f))]))};
}

if (process.argv[1] && pathToFileURL(resolve(process.argv[1])).href===import.meta.url){
  const rows=assignments(), fields=Object.keys(rows[0]);
  for(const cohort of ['calibration','held_out']){
    const data=rows.filter(r=>r.cohort===cohort);
    writeFileSync(join(root,cohort+'.csv'),[fields,...data.map(r=>Object.values(r))].map(a=>a.join(',')).join('\n')+'\n',{flag:'wx'});
  }
}
