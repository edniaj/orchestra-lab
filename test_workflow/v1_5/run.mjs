// Separate follow-up. Use exactly the original per-attempt driver, including
// the common spec, budgets, tests, saved design and mandatory M4 restart.
import {readFileSync,writeFileSync,mkdirSync,existsSync} from 'node:fs';
import {resolve,join,relative,isAbsolute,sep} from 'node:path';
import {parseArgs} from 'node:util';
import {protocol,inputs,requireControls,root,hash,json} from '../runner/evaluator.mjs';

const read=f=>readFileSync(f,'utf8');
const here=import.meta.dirname;
const options={};
for(const name of ['live','base','python','codex','controls']) options[name]={type:'string'};
options.build={type:'boolean'};
const {values:v}=parseArgs({options});
const base=read(join(root,'runner','run.mjs'));
const source=base.slice(0,base.indexOf('\nfunction comparisons('))
  .replaceAll("from './","from '../runner/")+'\nexport {attempt};\n';
const target=join(here,'frozen-attempt.mjs');
if(v.build){
  if(v.live || source.length<2000 || !source.includes('async function attempt(')) throw Error('Check frozen launcher');
  writeFileSync(target,source,{flag:'wx'});
} else {
  if(read(target)!==source) throw Error('Attempt driver drift');
  const plan=read(join(here,'plan.csv')).trim().split(/\r?\n/);
  const keys=plan.shift().split(',');
  const rows=plan.map(line=>Object.fromEntries(line.split(',').map((val,i)=>[keys[i],val])));
  const pairing=rows.find(r=>r.attempt_id===v.live);
  if(!pairing || pairing.host!==process.platform || !v.base || !v.python || !v.codex || !v.controls)
    throw Error('Select one matching host, assignment, controls, Python, Codex and output base');
  const raw=protocol().find(r=>r.attempt_id===pairing.plain_codex);
  if(raw.method!=='codex'||raw.repo_setup!=='original'||raw.mission!==pairing.mission||
     raw.compaction!==pairing.compaction||raw.block+'-v15'!==pairing.attempt_id) throw Error('Control mismatch');
  const row={...raw,attempt_id:v.live,method:'v15',workflow_id:'v15',workflow:'V1.5',
             position:'followup',research_spec:'v1_5/research.md',same_method_other_setup_id:''};
  const assigned=inputs(row),reference=inputs(raw);
  const v1=inputs({...raw,research_spec:'research/v1.md'}).research;
  const lean=v1.replace(/ Read required project guidance\.[^.]*reassess\./,'').split('\n\nRecord verified facts')[0];
  if(!assigned.research.trim() || assigned.research.trim()!==lean.trim() ||
     reference.ticket!==assigned.ticket || reference.delivery!==assigned.delivery)
    throw Error('Unexpected prompt change');
  const image=json(join(v.controls,row.mission,'controls.json')).image;
  const hashes=requireControls(resolve(v.controls),row.mission,image);
  const out=join(resolve(v.base),row.attempt_id);
  const rel=relative(resolve(root,'..'),out);
  if(!(isAbsolute(rel)||rel.startsWith('..'+sep)) || existsSync(out)) throw Error('Expected an unused external directory');
  const {attempt}=await import('./frozen-attempt.mjs');
  mkdirSync(out);
  const record={pairing,row,originalHashes:hashes,driver:hash(source),plan:hash(read(join(here,'plan.csv'))),
                launcher:hash(read(join(here,'run.mjs'))),research:hash(assigned.research)};
  writeFileSync(join(out,'followup.json'),JSON.stringify(record,null,2)+'\n',{flag:'wx'});
  const result=await attempt(row,{out,model:'gpt-6.3-astra',effort:'high',python:v.python,codex:v.codex,image},hashes);
  console.log(result.attempt_id,result.status,result.run_id);
  if(result.protocol_deviation||result.status==='infrastructure_failure')process.exitCode=1;
}
