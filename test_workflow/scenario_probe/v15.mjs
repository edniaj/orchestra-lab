// One M3 diagnostic. Reuse the plain probe's exact blank view and original V1.5 prompt.
import {join,resolve} from 'node:path';
import {pathToFileURL} from 'node:url';
import {mkdirSync,readdirSync,readFileSync} from 'node:fs';
import {execFileSync} from 'node:child_process';
import assert from 'node:assert/strict';
import {json,write,hash,inputs,requireControls} from '../runner/evaluator.mjs';
const [action,baseArg,codex]=process.argv.slice(2);
assert(action==='--live' && process.platform==='win32' && baseArg && codex);
const base=resolve(baseArg);
const evidence=join(base,'evidence'),probe=join(evidence,'blank1');
const receipt=json(join(probe,'B15-blank','followup.json'));
const v15=json(join(evidence,'followup','B15-v15','followup.json'));
const manifest=dir=>json(join(dir,readdirSync(dir,{withFileTypes:true}).find(x=>x.isDirectory()).name,'manifest.json'));
const reference=manifest(join(evidence,'followup','B15-v15'));
const blank=manifest(join(probe,'B15-blank'));
const python=join(base,'judge.exe');
for(const k of ['model','effort','cli','python','trigger','limits','image','hashes','app_hash','checkout']){
  assert.deepEqual(reference[k],blank[k],k);
}
for(const [cmd,id] of [[python,'python'],[codex,'cli']])
  assert.equal(execFileSync(cmd,['--version'],{encoding:'utf8',windowsHide:true}).trim(),reference[id]);
assert.equal(process.version,reference.node);
assert.equal(reference.trigger,null);
assert.equal(reference.effort,'high');
const hashes=requireControls(join(base,'controls3'),'M3',reference.image);
assert.deepEqual(hashes,reference.hashes);
assert.deepEqual(reference.row,v15.row);
assert.equal(v15.row.mission,'M3');
assert.equal(v15.row.method,'v15');
assert.equal(v15.row.repo_setup,'original');
assert.equal(hash(readFileSync(join(probe,'one.mjs'))),receipt.driver);
assert.equal(hash(readFileSync(join(probe,'view.mjs'))),receipt.view);
assert.equal(receipt.visible_hash,hash(''));
const row={...v15.row,attempt_id:'B15-v15blank',position:'diagnostic',workflow:'V1.5 (empty scenario)',
  baseline_id:'B15-blank',same_setup_codex_id:'B15-blank',plain_codex_id:'B15-blank'};
for(const [k,s] of Object.entries(inputs(row))) assert.equal(hash(s),reference.inputs[k]);
const n=Number(process.env.GIT_CONFIG_COUNT||0);
process.env.GIT_CONFIG_COUNT=String(n+1);
process.env['GIT_CONFIG_KEY_'+n]='core.longpaths';
process.env['GIT_CONFIG_VALUE_'+n]='true';
const {attempt}=await import(pathToFileURL(join(probe,'one.mjs')));
const study=join(evidence,'blankV15'),out=join(study,row.attempt_id);
mkdirSync(study);
mkdirSync(out);
write(join(out,'followup.json'),{...receipt,row,original:reference.row,research:v15.research,
  prior:reference.run_id,blankControl:blank.run_id,launcher:hash(readFileSync(import.meta.filename))});
const result=await attempt(row,{out,model:reference.model,effort:reference.effort,
  python,codex,image:reference.image},hashes);
console.log(result.attempt_id,result.status,result.run_id);
if(result.protocol_deviation||result.status==='infrastructure_failure')process.exitCode=1;
