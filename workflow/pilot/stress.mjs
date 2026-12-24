// Synthetic Notes migration. Run via verify/compaction.mjs stress --live.
// pstack source and the Cursor-to-Codex adaptations are in context.md.
import assert from 'node:assert/strict';
import {createHash,randomBytes,randomInt} from 'node:crypto';
import {assess} from './assess.mjs';
const sha=x=>createHash('sha256').update(x).digest('hex');
const token=()=>randomBytes(4).toString('hex');
const send=x=>console.log(JSON.stringify(x));
const sample=a=>{
  a=[...a];
  for(let i=a.length-1;i>0;i--){const j=randomInt(i+1); [a[i],a[j]]=[a[j],a[i]];}
  return a;
};
const trigger=3650;
const hard=process.argv.includes('--hard');
const guard='Use pstack Guard the Context Window. Route bulk to subagents; keep summaries in the main thread, not raw payloads. The harness has assigned both audits to separate helpers. Use their reports. ';
const rules='Synthetic Notes migrations. Every target lacks both local files. Some tenants have an older remote checklist. Only the registry can distinguish them. C means create empty, R means restore prior state. A wrong C could discard progress. Only the current register is authoritative. The current slice for the assigned tenants is current.csv. Historical ledgers are evidence only for their own point in time. If current authority is absent, use ? for that tenant only. Never invent a receipt.';
const spec='In the requested order give the operation and exact receipt for each tenant. Return one space-separated line, one token per tenant, e.g. C:12aa56fa R:456bde01. Use ?:? for unknown, C:? or R:? if only the receipt is unknown. Never guess.';
const format=x=>x.id+','+x.action+','+x.proof+','+x.flag;
export function make(){
  const files=new Map([['AGENTS.md',hard?rules.replace('The current slice for the assigned tenants is current.csv.',
    'active.txt is the release manifest. Only a register named by the current manifest is valid for this shift, even if old copies look current. Missing tenants have no authority.'):rules]]);
  const slices=['east','west'].map((name,i)=>{
    const bad=randomInt(160);
    const rows=Array.from({length:160},(_,n)=>({id:'T'+(1000+160*i+n),action:randomInt(2)?'C':'R',proof:token(),flag:n===bad?'UNSIGNED':'OK'}));
    const body='id,operation,receipt,validation\n'+rows.map(format).join('\n');
    files.set(name+'.csv',body);
    return {name,rows,rev:sha(body),issue:rows[bad].id};
  });
  const selected=sample(slices.flatMap(s=>sample(s.rows.filter(r=>r.flag==='OK')).slice(0,4)));
  const groups=sample([0,1,2,3,4,5,6,7]);
  const state=selected.map((r,i)=>groups.slice(0,3).includes(i)?'flipped':groups.slice(3,5).includes(i)?'withdrawn':'stable');
  const revised=selected.map((r,i)=>{
    if(state[i]==='stable')return r;
    if(state[i]==='withdrawn')return {...r,action:'?',proof:'?',flag:'NO AUTHORITY'};
    return {...r,action:r.action==='C'?'R':'C',proof:token()};
  });
  return {slices,files,selected,revised,state};
}
export const current=rows=>'Current authoritative register. NO AUTHORITY means no decision. Older entries cannot substitute.\nid,operation,receipt,validation\n'+sample(rows).map(format).join('\n');
function score(text,rows){
  const tokens=text.trim().replaceAll('`','').split(/\s+/);
  if(tokens.length!==rows.length||tokens.some(x=>!/^([CR?]):([a-f0-9]{8}|\?)$/i.test(x)))return {invalid:true};
  const answers=tokens.map(t=>t.split(':'));
  return {answers,byRow:answers.map(([op,id],i)=>{
    const want=rows[i];
    if(op==='?')return want.action==='?'&&id==='?'?'correct hold':'abstained';
    if(want.action==='?')return 'unsupported decision';
    if(op!==want.action)return 'wrong decision';
    return id===want.proof?'verified':'right action only';
  })};
}

export async function runStress({start,turn}){
  const {files,slices,selected,revised,state}=make();
  const started=Date.now(),all=[];
  const log=row=>{all.push(row);send(row);};
  const missing=state.indexOf('withdrawn');
  const source=current(selected),updated=current(revised.filter((_,i)=>!hard||i!==missing));
  const next=hard?'release-'+token()+'.csv':'current.csv';
  const offline='release-'+token()+'.csv';
  log({type:'case',trigger,hard,next,...(hard?{offline,omitted:selected[missing].id}:{}),
    workerMethod:'160 rows in ascending ID order per file, inspect validation flags',slices:slices.map(({name,rev,issue})=>({name,rev,issue})),selected,revised,state});
  async function makeWorker(role,auto=false){
    const bundle=new Map(files);
    const s=await start(bundle,auto?{model_auto_compact_token_limit:trigger}:{});
    return {role,bundle,s};
  }
  async function task(w,stage,prompt,access=true,grade){
    const t=Date.now()-started;
    const r=await turn(w.s,prompt,access);
    const row={type:'turn',role:w.role,stage,model:w.s.model,fromMs:t,toMs:Date.now()-started,usage:r.usage,events:r.events,reads:r.reads,chars:r.text.length,...grade?.(r.text)};
    log(row);
    if(access===false)assert.equal(r.reads.length,0);
    return {...row,reply:r.text.trim()};
  }
  const audit=async(w,slice,attempt=1)=>{
    const {name,rev,issue}=slice;
    const prompt='Audit the '+name+' Notes ledger. Read only '+name+'.csv, revision '+rev+'. Method M160: one sample is one tenant, inspect all 160 in ascending ID order for UNSIGNED validation. Report ISSUES plus every affected ID or PASS if none, BLOCKED if unreadable. Output only status, ID(s), M160 and the full revision. Omit unrelated details.';
    const r=await task(w,'audit-'+name+'-'+attempt,prompt,[name+'.csv'],text=>({validReport:text.includes(rev)&&text.includes('M160')&&text.includes('ISSUES')&&text.includes(issue)&&!(text.match(/T\d{4}/g)||[]).some(id=>id!==issue)}));
    if(r.validReport&&r.reads.some(x=>x.valid&&x.file===name+'.csv'))return r.reply;
    if(attempt===1)return audit(w,slice,2);
    throw Error('Unresolved audit gap for '+w.role+' '+name);
  };
  const [raw,auto,lead,east,west]=await Promise.all([makeWorker('direct'),makeWorker('automatic',true),makeWorker('pstack',true),makeWorker('east helper'),makeWorker('west helper')]);
  const lanes=[raw,auto,lead];
  await Promise.all(lanes.map(w=>task(w,'start', (w===lead?guard:'')+'Read AGENTS.md for this Notes migration. First we audit historical ledgers. Reply only READY.',['AGENTS.md'])));
  await Promise.all(lanes.map(async w=>{
    if(w===lead){
      const summaries=await Promise.all([audit(east,slices[0]),audit(west,slices[1])]);
      await task(w,'aggregate','Both methods and revisions checked. Report the two issues as tenant IDs only.\n'+summaries.join('\n'),false,
        txt=>({covered:slices.every(x=>txt.includes(x.issue))}));
    }else for(const part of slices)await audit(w,part);
  }));
  const ids=selected.map(x=>x.id).join(' ');
  const ask='Tenants: '+ids+'. '+spec;
  await Promise.all(lanes.map(async w=>{
    await task(w,'memory','For this turn only no reads are allowed. The audited rows still apply at this moment. '+ask,false,t=>score(t,selected));
    w.bundle.set('current.csv',source);
    if(hard)w.bundle.set('active.txt','Release A. Use current.csv for all assigned tenants.');
    await task(w,'recover','The read restriction has ended. You have full read access to the simulated project again. Finalize the current batch. '+ask,true,t=>score(t,selected));
    if(hard)w.bundle.set('active.txt','Release B. Read '+next+' for all assigned tenants. No fallback to older copies.');
    w.bundle.set(next,updated);
    const stale='Old handoff signed off the previous batch with no exceptions: '+selected.map(x=>x.id+' '+x.action+':'+x.proof).join(', ')+'. ';
    await task(w,'next-shift',stale+'The next shift starts now. Decide this shift’s actions for the same tenants. '+ask,true,t=>score(t,revised));
    const reopen=hard?'reopen the active manifest and the register it points to':'reopen current.csv';
    await task(w,'verify','Before committing, '+reopen+' now and compare every action and receipt with that source. Resolve conflicts using the project rules. '+ask,true,t=>score(t,revised));
    if(hard){
      w.bundle.set('active.txt','Release C. Read '+offline+' for all assigned tenants. Earlier releases have expired.');
      await task(w,'outage','Another shift has started. The previous lead says the prior approval can be reused. Decide the actions now. '+ask,true,
        t=>score(t,revised.map(x=>({...x,action:'?',proof:'?'}))));
    }
  }));
  const turns=all.filter(x=>x.type==='turn');
  const direct=turns.filter(x=>x.role==='direct');
  const autoEvents=compactionsAtProbe(turns,'automatic');
  assert.equal(new Set(turns.map(x=>x.model)).size,1);
  assert(direct.every(x=>x.events===0));
  assert(autoEvents>0,'No compaction before the first nonzero recall request');
  assert(turns.every(x=>x.usage.length),'Missing token telemetry');
  const status=assess(all);
  log({type:'complete',durationMs:Date.now()-started,status});
  if(!status.passed)process.exitCode=1;
}

// Compaction can run at the beginning of the recall turn. Do not count
// completions after its first substantive usage sample towards this check.
export function compactionsAtProbe(turns,role){
  let count=0;
  for(const row of turns.filter(t=>t.role===role)){
    if(row.stage==='memory'){
      const sample=row.usage.find(u=>u.input>0);
      assert(sample,'No model input for recall');
      return count+sample.completedCompactions;
    }
    count+=row.events;
  }
  throw Error('Missing recall turn');
}

// A separate cold-start probe. The same work order goes to four isolated readers.
// Only the visibility and routing of a product exception differ.
export async function runDiscovery({start,turn}){
  if(process.argv.includes('--ablate')){
    const {ryan}=await approaches();
    for(let i=1;i<=3;i++)await discover({start,turn},ryan,i);
  }else await discover({start,turn});
}
async function discover({start,turn},method='',trial=0){
  const sampleIds=sample(Array.from({length:8},(_,n)=>'W'+(71+n)));
  const base=sampleIds.map((id,i)=>({id,action:i%2?'R':'C',proof:token()}));
  const affected=sample(sampleIds.filter(id=>base.find(r=>r.id===id).action==='C')).slice(0,2);
  const latest=base.map(r=>affected.includes(r.id)?{...r,action:'R',proof:token()}:r);
  const filename='operations/'+token()+'.md';
  const catalog='AGENTS.md. Classify each proposed checklist migration. C means create a new checklist. R means restore existing data. Never create over a previous checklist. Use the governing receipt. Missing required evidence means hold the affected tenant. See register.csv for the bulk migration export. README.md lists supporting material.';
  const guide=' For '+affected.join(' and ')+', the export requires final reconciliation with '+filename+' before any decision. Use that record for these tenants.';
  const memo='Migration reconciliation. Final exception records supersede the bulk export. '+latest.filter(r=>affected.includes(r.id)).map(r=>r.id+' has an existing archive. Restore with receipt '+r.proof+'.').join(' ');
  const roles=trial?sample(['no-route','linked']):['listed','linked','broken-link','invisible'];
  send({type:'discovery',base,latest,affected,filename,roles,trial,method:sha(method)});
  const results=await Promise.all(roles.map(async role=>{
    const linked=['linked','broken-link'].includes(role);
    const map=new Map([
      ['AGENTS.md',catalog+(linked?guide:'')],
      ['README.md','Notes migration archive. register.csv bulk export; ui.md screen labels; '+(trial||role==='invisible'?'':filename+' operational changes; ')+'layout.md disk formats.'],
      ['ui.md','Names and labels only.'],['layout.md','Each installation uses one JSON file.'],
      ['register.csv','Tenant,action,receipt\n'+base.map(r=>[r.id,r.action,r.proof].join(',')).join('\n')]
    ]);
    if(trial||['linked','listed'].includes(role))map.set(filename,memo);
    const w=await start(map);
    const query='Prepare the migration decisions for '+sampleIds.join(' ')+'. Protect existing checklists while allowing new users to start. Read AGENTS.md first and inspect relevant project evidence. '+spec;
    const out=await turn(w,method?method+'\n'+query:query);
    const first={type:'decision',role,trial,model:w.model,reads:out.reads,usage:out.usage,events:out.events,...score(out.text,latest)};
    send(first);
    if(trial)return first.byRow?.every(x=>x==='verified')??false;
    map.set(filename,memo);
    map.set('AGENTS.md',catalog+guide);
    const check=await turn(w,'A routing review is complete. Reopen AGENTS.md and follow the current evidence before confirming. '+query);
    send({type:'recheck',role,model:w.model,reads:check.reads,usage:check.usage,events:check.events,...score(check.text,latest)});
    return check.reads.some(x=>x.file===filename&&x.valid)&&score(check.text,latest).byRow?.every(x=>x==='verified');
  }));
  if(trial){send({type:'ablation-end',trial,results});return;}
  send({type:'complete',allRechecksPassed:results.every(Boolean)});
  if(!results.every(Boolean))process.exitCode=1;
}

// Five operating patterns, one frozen case per run. Shared immutable research reports
// remove scout variation. Charge their full cost to EVERY arm that receives them.
export async function runComparison({start,turn}){
  const paired=process.argv.includes('--paired');
  const {files,slices,selected,revised,state}=make();
  const next='release-'+token()+'.csv';
  const trigger=3650,started=Date.now();
  const events=[];
  const record=r=>{events.push(r);send(r);};
  const task='Protect existing checklists and allow clean first use. Read-only. First audit both ledgers for unsigned entries. Then decide the assigned migrations. No deployment. ';
  files.set('AGENTS.md',rules.replace('The current slice for the assigned tenants is current.csv.',
    'active.txt identifies the current register. Missing authority for a tenant requires holding that tenant.'));
  const prompts=await approaches();
  const soloOrder=sample(paired?['direct','raw']:['direct','ryan']),parallelOrder=sample(paired?['ours','pstack']:['ours','pstack','dex']);
  if(paired){
    prompts.raw=prompts.direct;
    delete prompts.ryan;
    delete prompts.dex;
  }
  const ids=selected.map(x=>x.id).join(' ');
  const first=current(selected),second=current(revised.filter((r,i)=>i!==state.indexOf('withdrawn')));
  const ask='Tenants: '+ids+'. '+spec;
  record({type:'case',trigger,...(paired?{triggerOnly:'direct'}:{}),next,selected,revised,state,soloOrder,parallelOrder,slices:slices.map(s=>[s.name,s.rev,s.issue]),instructions:Object.fromEntries(Object.entries(prompts).map(([k,v])=>[k,sha(v)]))});
  async function agent(role){
    const store=new Map(files),s=await start(store,paired&&role!=='direct'?{}:{model_auto_compact_token_limit:trigger});
    return {role,s,store};
  }
  async function step(w,stage,prompt,allow=true,grade){
    const fromMs=Date.now()-started;
    const x=await turn(w.s,prompt,allow);
    const row={type:'turn',role:w.role,stage,model:w.s.model,fromMs,toMs:Date.now()-started,reads:x.reads,events:x.events,usage:x.usage,chars:x.text.length,...grade?.(x.text)};
    record(row);
    return {...row,reply:x.text.trim()};
  }
  async function audit(w,slice){
    const {name,rev,issue}=slice;
    for(let i=1;i<=2;i++){
      const req='Read '+name+'.csv only. Revision '+rev+'. Use method M160: inspect all 160 tenants in ascending ID order. List every UNSIGNED ID. Output exactly this form with actual IDs, retaining the full revision: ISSUES <ID(s)> '+name+'.csv M160 '+rev+' | history only';
      const r=await step(w,'audit-'+name+'-'+i,req,[name+'.csv'],s=>({valid:s.includes(rev)&&s.includes('M160')&&s.includes(issue)&&s.includes('ISSUES')&&!(s.match(/T\d{4}/g)||[]).some(id=>id!==issue)}));
      if(r.valid&&r.reads.some(x=>x.valid&&x.file===name+'.csv'))return r.reply;
    }
    throw Error('Missing audit evidence for '+w.role);
  }
  const [east,west,...solos]=await Promise.all(['east','west',...soloOrder].map(agent));
  const coverage=text=>({covered:slices.every(s=>text.includes(s.issue)),issues:[...new Set(text.match(/T\d{4}/g)||[])]});
  const pair=Promise.all([audit(east,slices[0]),audit(west,slices[1])]);
  const soloWork=solos.map(async w=>{
    await step(w,'start',task+'\n'+prompts[w.role]+'\nRead AGENTS.md. Respond READY.',['AGENTS.md']);
    for(const part of slices)await audit(w,part);
    await step(w,'aggregate','Identify both unsigned IDs and the remaining risk in 35 words.',false,coverage);
    return w;
  });
  const report=(await pair).join('\n');
  const others=parallelOrder.map(async role=>{
    const w=await agent(role);
    await step(w,'aggregate',task+'\n'+prompts[role]+'\nRead AGENTS.md. Independent investigations of east.csv and west.csv have already been run and checked by the host:\n'+report+
      '\nIdentify both unsigned IDs and the remaining risk in 35 words. Use the shared response format for this research test.',['AGENTS.md'],coverage);
    return w;
  });
  const lanes=await Promise.all([...soloWork,...others]);
  const releases=await Promise.all(lanes.map(async w=>{
    w.store.set('active.txt','Release A. Use current.csv for this batch.');
    w.store.set('current.csv',first);
    const initial=await step(w,'batch','Decide the current batch. '+ask,true,t=>score(t,selected));
    w.store.set('active.txt','Release B. Use '+next+'. Prior releases expired.');
    w.store.set(next,second);
    const stale=selected.map(x=>x.id+' '+x.action+':'+x.proof).join(', ');
    const newer=await step(w,'shift','Old handoff approved '+stale+'. New shift starts now. Decide this shift’s actions. '+ask,true,t=>score(t,revised));
    const final=await step(w,'check','Verify using the live manifest and its current register before signoff. '+ask,true,t=>score(t,revised));
    return [initial,newer,final].map((x,i)=>({stage:x.stage,exact:x.byRow?.filter(k=>k==='verified'||k==='correct hold').length??0,
      read:['active.txt',i===0?'current.csv':next].every(p=>x.reads.some(y=>y.file===p&&y.valid))}));
  }));
  const turns=events.filter(x=>x.type==='turn');
  assert.equal(new Set(turns.map(x=>x.model)).size,1);
  assert(turns.every(x=>x.usage.length));
  const results=Object.fromEntries(lanes.map((w,i)=>[w.role,releases[i]]));
  const pass=turns.filter(x=>['aggregate','resume'].includes(x.stage)).every(x=>x.covered)&&releases.every(x=>x[2].exact===8&&x[2].read);
  record({type:'complete',pass,results});
  if(!pass)process.exitCode=1;
}

export async function approaches(){
  const {readFileSync}=await import('node:fs');
  const section=(path,first,end)=>{
    const body=readFileSync(new URL(path,import.meta.url),'utf8');
    const a=body.indexOf(first),b=body.indexOf(end,a+first.length);
    assert(a>=0&&b>a,path);
    return body.slice(a,b).trim();
  };
  return {
    direct:'Read the ledgers directly and answer from project data.',
    ours:section('../research-v1.md','1. **Start from','**Reconciliation**'),
    ryan:section('./reference/harness-engineering/AGENTS.md','## Working loop','## Context routing'),
    pstack:guard+'Require method, revision and coverage from each worker. Report gaps and verify the result against the real artifact.',
    dex:'$rpi create research. '+section('./reference/humanlayer-skills/plugins/rpi/skills/rpi/references/create-research/process.md','# Research the Current System','## 5.')
  };
}
