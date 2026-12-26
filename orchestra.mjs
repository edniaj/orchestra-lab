#!/usr/bin/env node
import {mkdtempDisposable,readFile,realpath} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join,resolve,dirname} from 'node:path';
import {openTransport} from './test_workflow/runner/transport.mjs';
import {frame} from './orchestra/agents.mjs';
import {ROLE_EFFORTS,validateBrief,requireThat} from './orchestra/contract.mjs';
import {execute} from './orchestra/run.mjs';
import {createRun,recording,readState,summary} from './orchestra/records.mjs';
import {catalog,selection,skillText} from './orchestra/skills.mjs';
import {capture} from './orchestra/snapshot.mjs';
import {chooseMaps,question} from './orchestra/maps.mjs';

const usage = 'node orchestra.mjs frame BRIEF.json | run BRIEF.json | /arena BRIEF.json | policy | skills [NAME] | status RUN_DIR | resume RUN_DIR\nSee workflow/implementation.md for the brief and the Notes behind each stage.';
const print = value=>console.log(JSON.stringify(value,null,2));

async function withModel(brief,signal,work,record) {
  await using tmp = await mkdtempDisposable(join(tmpdir(),'orchestra-model-'));
  const log = (workerId,kind,data)=>record?.event({workerId,kind,data});
  const connections = new Map();
  function onIsolation(id,data) {
    if (!record) console.error('Frame effort:',data.reasoning_effort);
    return log(id,'isolation',data);
  }
  async function run(job) {
    const {effort} = job;
    if (!connections.has(effort)) connections.set(effort,openTransport({
      cwd:tmp.path,codex:'codex',model:brief.model,effort,trigger:null,signal,onIsolation,
      onUsage:(id,data)=>log(id,'usage',data),onCompaction:id=>log(id,'compaction'),
      onMeterIssue:(id,data)=>log(id,'meter-issue',data)
    }));
    return (await connections.get(effort)).run(job);
  }
  try {return await work({run})}
  finally {
    const results = await Promise.allSettled([...connections.values()].map(async pending=>(await pending).close()));
    const failed = results.find(r=>r.status==='rejected');
    if (failed) throw failed.reason;
  }
}

async function main([action,arg,...rest]) {
  if (!action || ['--help','help','-h'].includes(action)) return console.log(usage);
  if (action==='policy' && arg===undefined) return print(ROLE_EFFORTS);
  if (action==='skills' && !rest.length)
    return arg ? console.log(skillText(arg.replace(/^\//,''))) : print(catalog());
  requireThat(['frame','run','/arena','status','resume'].includes(action) && arg && !rest.length,usage);
  if (action==='status') return print(summary(readState(arg)));
  const ctl = new AbortController();
  process.once('SIGINT',()=>ctl.abort(Error('Interrupted')));
  const {signal} = ctl;
  let dir,initial;
  if (action==='resume') dir=resolve(arg);
  else {
    const b = JSON.parse((await readFile(arg,'utf8')).replace(/^\uFEFF/,''));
    if (b?.effort==='roles') b.effort=ROLE_EFFORTS;
    validateBrief(b,action==='frame');
    if (action==='frame') return console.log(await withModel(b,signal,c=>frame(c,b)));
    const choices = selection(b);
    if (action==='/arena' && !choices.plan.includes('arena')) choices.plan.push('arena');
    b.skills=choices;
    b.repo = await realpath(resolve(dirname(arg),b.repo));
    initial=await capture(b.repo);
    if (!await chooseMaps(b,initial)) {
      print({phase:'awaiting-map-choice',question,
        next:'Ask the owner. Set directoryMaps in the brief to true for yes or false for no, then repeat the command.'});
      process.exitCode=3;
      return;
    }
    dir=createRun(b);
  }
  console.error('Run directory',dir);
  const record = recording(dir,phase=>console.error('Stage',phase));
  try {
    const state = readState(dir);
    requireThat(!['delivered','blocked'].includes(state.phase),'This run has finished. Use status to inspect it.');
    validateBrief(state.brief);
    const result = await withModel(state.brief,signal,client=>execute({state,client,record,signal,initial}),record);
    print(summary(result));
    if (result.phase!=='delivered') process.exitCode=2;
  } finally {record.close()}
}

main(process.argv.slice(2)).catch(error=>{console.error(error.message);process.exitCode=1});
