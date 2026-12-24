// Protocol and local fixture operations. Importing this module launches nothing.
import {execFile,execFileSync} from 'node:child_process';
import {promisify} from 'node:util';
import {join,relative,resolve,sep} from 'node:path';
import {createHash} from 'node:crypto';
import {cpSync,mkdirSync,readFileSync,readdirSync,writeFileSync} from 'node:fs';

const execute=promisify(execFile);
export const root=resolve(import.meta.dirname,'..');
export const read=p=>readFileSync(p,'utf8');
export const json=p=>JSON.parse(read(p));
export const write=(p,x)=>writeFileSync(p,JSON.stringify(x,null,2)+'\n',{flag:'wx',flush:true});
export const hash=x=>createHash('sha256').update(x).digest('hex');
const driver=join(root,'cases','fixture.py');
export const git=(checkout,...args)=>execFileSync('git',['-C',checkout,...args],{
  encoding:'utf8',windowsHide:true,timeout:30000
}).trim();
export const revision='47fe39af56ecd0ad73b9c7562511015e96b91b80';

function fingerprint(dir){
  const files=readdirSync(dir,{recursive:true,withFileTypes:true}).filter(d=>
    d.isFile() && !d.name.endsWith('.pyc') && !d.parentPath.includes('__pycache__'));
  const rows=files.map(d=>{
    const path=join(d.parentPath,d.name);
    return relative(dir,path).split(sep).join('/')+' '+hash(readFileSync(path));
  });
  return hash(rows.sort().join('\n'));
}

export function protocol(){
  const matrix=read(join(root,'matrix.csv')).trim().split(/\r?\n/);
  // The fixed assignment file has simple identifiers and labels, no quoted fields.
  const keys=matrix.shift().split(',');
  const table=matrix.map(line=>{
    const cells=line.split(',');
    if(cells.length!==keys.length||line.includes('"')) throw Error('Unexpected matrix format');
    return Object.fromEntries(keys.map((key,index)=>[key,cells[index]]));
  });
  if(table.length!==80 || new Set(table.map(r=>r.attempt_id)).size!==80) throw Error('Incomplete matrix');
  const cells=new Set();
  for(const row of table){
    const {method,mission,compaction,repo_setup}=row;
    const control=method==='codex';
    if(!/^M[1-4]$/.test(mission)||!['codex','ryan','pstack','dex','v1'].includes(method)||
       !['default_compaction','early_compaction'].includes(compaction)||
       !['original','guided'].includes(repo_setup)||row.delivery_spec!=='delivery.md'||
       row.research_spec!==(control?'':'research/'+method+'.md')||
       !/^B\d\d$/.test(row.block)||row.attempt_id!==row.block+'-'+method)
      throw Error('Invalid assignment');
    cells.add([mission,method,compaction,repo_setup].join('/'));
    for(const [id,setup] of [[row.baseline_id,'original'],[row.same_setup_codex_id,repo_setup],
                             [row.guided_codex_id,'guided']]){
      const c=table.find(r=>r.attempt_id===id);
      if(!c||c.mission!==mission||c.method!=='codex'||c.compaction!==compaction||c.repo_setup!==setup)
        throw Error('Mismatched control for '+row.attempt_id);
    }
  }
  if(cells.size!==80) throw Error('Duplicate or missing factor combination');
  return table;
}

export function inputs(row){
  const book=read(join(root,'README.md'));
  const ticket=book.split('### '+row.mission+' · ')[1]?.split('\n').find(x=>x.startsWith('> '))?.slice(2).trim();
  if(!ticket) throw Error('Missing owner request');
  return {ticket,delivery:read(join(root,row.delivery_spec)),
          research:row.research_spec?read(join(root,row.research_spec)):''};
}
export function fingerprints(mission){
  const dir=join(root,'cases',mission);
  return {
    pin:revision,fixture:fingerprint(join(dir,'project')),hidden:fingerprint(join(dir,'hidden')),
    reference:fingerprint(join(dir,'reference')),driver:hash(readFileSync(driver)),
    reporter:hash(readFileSync(join(root,'cases','_results.py'))),
    guidance:fingerprint(join(root,'guidance','overlay')),runner:fingerprint(import.meta.dirname),
    matrix:hash(readFileSync(join(root,'matrix.csv'))),research:fingerprint(join(root,'research')),
    delivery:hash(readFileSync(join(root,'delivery.md'))),tickets:hash(readFileSync(join(root,'README.md')))
  };
}

export async function fixture(python,args) {
  try {
    await execute(python,['-B',driver,...args],{windowsHide:true,timeout:720000,maxBuffer:2**20});
  } catch(err) {
    // The grader returns 1 for a completed negative control and failing submissions.
    if(err.code!==1||args[0]==='prepare') throw Error('Fixture operation failed: '+args[0]);
    const output=args[args.indexOf('--out')+1];
    const result=json(join(output,'result.json'));
    if(result.status!=='did_not_pass' && result.passed!==false) throw Error('Incomplete fixture operation');
  }
}

export async function calibrate({python,image,out,missions}){
  const controls=await Promise.allSettled(missions.map(async mission=>{
    const dir=join(out,mission);
    mkdirSync(dir);
    const hashes=fingerprints(mission);
    for(const kind of ['starter','reference']){
      const target=join(dir,kind);
      await fixture(python,['grade',mission,'--kind',kind,'--out',target,'--image',image]);
    }
    const validation=verifyControls(dir,mission,image);
    write(join(dir,'controls.json'),{mission,image,hashes,...validation});
    console.log('Calibrated',mission);
  }));
  for(const result of controls) if(result.status==='rejected') throw result.reason;
}

function verifyControls(dir,mission,image){
  const load=kind=>{
    const result=json(join(dir,kind,'result.json'));
    if(result.kind!==kind||result.mission!==mission||result.pin!==revision||result.image!==image||
       !result.phases?.some(x=>x.phase==='hidden')||!result.phases.some(x=>x.phase==='public'))
      throw Error('Wrong control setup');
    return result;
  };
  const starter=load('starter'),reference=load('reference');
  const failing=starter.phases.find(p=>p.phase==='hidden').checks
    .filter(c=>c.check_status==='fail' && c.check_id.startsWith('acceptance_suite.'))
    .map(c=>c.check_id);
  if(starter.status!=='did_not_pass'||!failing.length||reference.status!=='pass'||
     reference.phases.some(p=>!p.passed||!p.checks.length))
    throw Error('Control outcomes require investigation for '+mission);
  return {starter_failures:failing,reference_status:reference.status};
}

export function requireControls(controls,mission,image){
  const dir=join(controls,mission);
  const evidence=json(join(dir,'controls.json'));
  const hashes=fingerprints(mission);
  if(evidence.image!==image || evidence.mission!==mission ||
      JSON.stringify(evidence.hashes)!==JSON.stringify(hashes)) throw Error('Stale calibration for '+mission);
  verifyControls(dir,mission,image);
  return hashes;
}

export function snapshot(ws,checkout,target){
  mkdirSync(target);
  cpSync(join(checkout,'pilotapp'),join(target,'pilotapp'),{recursive:true});
  cpSync(join(checkout,'SCENARIO.md'),join(target,'SCENARIO.md'));
  ws.materialize(target);
}
