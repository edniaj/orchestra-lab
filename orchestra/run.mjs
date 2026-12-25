import {agents} from './agents.mjs';
import {builderReport,filled,requireThat,validateBrief,validatePlan,verdict} from './contract.mjs';
import {capture,digest,validateTree,makePatch} from './snapshot.mjs';
import {runCheck} from './checks.mjs';
import {entryPoints,findMap,managed,mapPath,refreshMaps} from './maps.mjs';

export function changedPaths(base,files) {
  const union = new Set([...base.keys(),...files.keys()]);
  return [...union].filter(p=>!base.has(p) || !files.has(p) || !base.get(p).equals(files.get(p))).sort();
}

function restore(base,state) {
  const files = new Map(base);
  for (const [p,v] of state.changes ?? []) {
    if (v === null) files.delete(p);
    else files.set(p,Buffer.from(v,'base64'));
  }
  validateTree(files);
  requireThat(!state.revision || digest(files) === state.revision,'Checkpoint contents changed');
  return files;
}

function logs(rows) {
  return rows.map(r=>{
    const s = r.output;
    return 'Check '+r.id+' exit '+r.code+'\n'+(s.length<=4000?s:s.slice(0,2000)+'\n[abridged]\n'+s.slice(-2000));
  }).join('\n');
}

// Private edits live only in memory until a complete wave can be checkpointed.
// A new process can resume an interrupted wave from the prior successful one.
export async function execute({state,client,record,signal,codex='codex',check=runCheck,read=capture,patch=makePatch,initial}) {
  const {brief:b} = state;
  validateBrief(b);
  const base = initial ?? await read(b.repo), original = digest(base);
  requireThat(!state.base || state.base===original,'Source changed since checkpoint. Start a fresh run.');
  state.base = original;
  let files = restore(base,state);
  const trace = row=>record.event(row);
  const options = {brief:b,base,client,trace,signal};
  const save = phase=>{
    signal.throwIfAborted();
    state.phase = phase;
    state.revision = digest(files);
    state.changes = changedPaths(base,files).map(p=>[p,files.has(p)?files.get(p).toString('base64'):null]);
    record.save(state);
  };
  const block = reason=>{
    state.reason = reason;
    save('blocked');
    return state;
  };
  if(state.pendingBlocker)return block(state.pendingBlocker);
  const all = b.checks.map((_,i)=>i);
  async function test(copy,stage,ids=all) {
    const rows = [], revision = digest(copy);
    for (const id of ids) {
      signal.throwIfAborted();
      let outcome;
      try { outcome=await check({files:copy,argv:b.checks[id],codex,signal}); }
      catch(error){
        signal.throwIfAborted();
        if(error.name!=='TimeoutError')throw error;
        outcome={code:124,output:'Approved check timed out. No passing result.'};
      }
      const {code,output}=outcome;
      requireThat(Number.isInteger(code) && typeof output==='string','No check result');
      const row = {stage,id,revision,code,output};
      // The verifier can be interrupted or return malformed output. Commit a
      // failing observation before any later command or verdict can replace it.
      if (code!==0 && stage!=='baseline') {
        const failed = state.failedChecks ??= [];
        if (!failed.some(r=>r.revision===revision && r.id===id && r.stage===stage)) {
          failed.push(row);
          record.save(state);
        }
      }
      record.check(row);
      rows.push(row);
    }
    return rows;
  }
  async function build(tasks,finding) {
    const start = files;
    const workers = await Promise.allSettled(tasks.map(async task=>{
      const privateFiles = new Map(start);
      const checkTask = ()=>test(privateFiles,'worker-'+task.id,task.checks);
      const report = builderReport(await team.build(privateFiles,state.plan,task,async()=>logs(await checkTask()),finding,logs(state.baseline)));
      if (report.status==='blocked') {
        const reason=task.id+': '+report.summary;
        // A completed blocker is durable even if a sibling is still working.
        // Save only the last merged candidate, never private edits.
        state.pendingBlocker=[state.pendingBlocker,reason].filter(Boolean).join('\n');
        record.save(state);
        return {blocked:reason};
      }
      const changed = changedPaths(start,privateFiles);
      requireThat(changed.every(p=>task.writes.includes(p)),'Out-of-scope change');
      const local = await checkTask();
      return {id:task.id,privateFiles,changed,summary:report.summary,local};
    }));
    signal.throwIfAborted();
    const blocked = workers.filter(w=>w.value?.blocked).map(w=>w.value.blocked);
    if (blocked.length) return {blocked:blocked.join('\n')};
    const failed = workers.find(w=>w.status==='rejected');
    if (failed) throw failed.reason;
    const results = workers.map(w=>w.value);
    const merged = new Map(start);
    for (const {changed,privateFiles} of results) for (const p of changed) {
      if (privateFiles.has(p)) merged.set(p,privateFiles.get(p));
      else merged.delete(p);
    }
    if (state.mapsReady) refreshMaps(merged);
    validateTree(merged);
    (state.work ??= []).push(...results.map(({id,summary,changed,local})=>({id,summary,changed,
      checks:local.map(({id,code,revision})=>({id,code,revision}))})));
    files = merged;
    return {changed:changedPaths(start,files).length};
  }

  requireThat(!['blocked','delivered'].includes(state.phase),'This run has finished');
  if (!state.research && !state.mapsReady && b.directoryMaps!==false) {
    if (findMap(base)) {
      refreshMaps(files);
      state.mapsReady=true;
    } else if (b.directoryMaps===true) {
      save('mapping');
      const answer=await agents(options).map();
      refreshMaps(files,entryPoints(base,answer));
      state.mapsReady=true;
    }
  }
  const team=agents({...options,workspace:files});
  if (!state.research) {
    save('research');
    state.research = await team.research();
    save('plan');
  }
  if (!state.plan) {
    const plan = await team.plan(state.research);
    if (filled(plan.blocked)) return block(plan.blocked);
    validatePlan(plan,b,base);
    state.plan = plan;
    state.wave = 0;
    state.repairs = 0;
    save('baseline');
  }
  const waves = validatePlan(state.plan,b,base);
  if (state.mapsReady) for (const task of state.plan.tasks) for (const path of task.writes) {
    if (mapPath(path) && managed(files.get(path),path))
      return block('The plan assigned a generated map to a builder. Orchestra maintains '+path);
  }
  if (!state.baseline) {
    state.baseline = await test(base,'baseline');
    save('build');
  }
  while (state.wave < waves.length) {
    const {blocked} = await build(waves[state.wave]);
    if (blocked) return block(blocked);
    state.wave++;
    save(state.wave===waves.length?'verify':'build');
  }
  for (;;) {
    if (state.phase === 'fix') {
      const {owner,finding} = state.review;
      const task = state.plan.tasks.find(t=>t.id===owner);
      const {changed,blocked} = await build([task],finding+'\n'+logs(state.results));
      state.repairs++;
      if (blocked) return block(blocked);
      if (!changed) return block('Repair made no changes. '+finding);
      delete state.review;
      delete state.results;
      save('verify');
    }
    const paths = changedPaths(base,files);
    if (!paths.some(p=>!state.mapsReady || !mapPath(p) || !(managed(base.get(p)) || managed(files.get(p)))))
      return block('No change to verify. See worker reports.');
    const revision = digest(files);
    if (state.reviewCheckPending) return block('Reviewer check could not complete. Verification remains open.');
    const failures = () => (state.failedChecks ?? []).filter(r=>r.revision===revision);
    const prior = failures();
    const candidate = await patch(base,files);
    requireThat(candidate.length,'Empty patch for changed files');
    const results = await test(files,'integrated');
    const repeat=state.history?.flatMap(({review})=>review.cases.filter(c=>c.status!=='pass').map(c=>c.id))??[];
    const review = await team.verify(files,state.plan,paths,
      (repeat.length?'Independently reproduce previously failing case IDs '+JSON.stringify([...new Set(repeat)])+' on these exact bytes.\n':'')+
      'Before edits\n'+logs(state.baseline)+'\nIntegrated checks\n'+logs(results)+
      (prior.length?'\nEarlier failures on this revision still prevent delivery\n'+logs(prior):''),
      async()=>{
        requireThat(!state.reviewCheckPending,'Reviewer check did not complete');
        state.reviewCheckPending = revision;
        record.save(state);
        const rows = await test(files,'reviewer');
        delete state.reviewCheckPending;
        record.save(state);
        return logs(rows);
      });
    if (state.reviewCheckPending) return block('Reviewer check could not complete. Verification remains open.');
    for (const row of failures()) results[row.id] = row;
    requireThat(digest(files)===revision && results.every(r=>r.revision===revision),'Stale verification');
    const outcome = verdict(review,b,results,state.plan);
    state.review = review;
    state.results = results;
    (state.history ??= []).push({revision,review,outcome});
    if (outcome==='pass') {
      if (digest(await read(b.repo))!==original) return block('Source changed during the run. Start a fresh run.');
      signal.throwIfAborted();
      record.deliver(candidate);
      save('delivered');
      return state;
    }
    if (outcome!=='fix' || state.repairs>=b.retries)
      return block((outcome==='fix'?'Repair budget used. ':'')+(review.finding || 'Verification incomplete or a check failed.'));
    save('fix');
  }
}
