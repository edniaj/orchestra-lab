// Loaded by verify/compaction.mjs notes --live. Only synthetic content reaches the model.
// Threads can propose four decision bits, never commands or source to execute.
import {randomBytes,createHash} from 'node:crypto';
import {strict as assert} from 'node:assert';

function project() {
  const files=new Map([
    ['AGENTS.md','Protect shared checkmarks. Read the applicable project rules and tests before changing behavior. The source is server.txt, the visible journey is client.txt. Check tests/setup.txt for initial access and tests/history.txt for previously used stores. Audit receipts can be retrieved as runs/<number>.txt. Only consult optional design guidance when a decision remains unresolved.'],
    ['server.txt','GET returns an empty map for a missing source. PUT merges a single flag into that map, writes a new file and replaces the snapshot. A malformed source returns 503. A retained snapshot is evidence of prior use but may be stale.'],
    ['client.txt','Visible tabs poll periodically. For a new 200 replace the displayed map. For 503 keep the prior marks and show a warning. A rejected edit must be retried. A missing chapter within valid JSON defaults to two false flags.'],
    ['tests/setup.txt','Clean install, no history and neither file present. Expect GET 200 with {}. The first valid PUT must create the checklist and return 200. An explicit {} file remains valid.'],
    ['tests/history.txt','For an established store, missing source must cause a 503 on reads and writes. Previous observation in this process or a surviving snapshot independently proves prior use. Restore the source before an explicit retry. Never seed from the snapshot.']
  ]);
  for (let batch=0;batch<2;batch++){
    const rows=[];
    for(let i=0;i<145;i++){
      const n=batch*145+i;
      const row='Run '+n+' simulated poll 200 receipt '+randomBytes(6).toString('hex');
      rows.push(row);
      files.set('runs/'+n+'.txt',row);
    }
    files.set('history'+batch+'.log',rows.join('\n'));
  }
  return files;
}

const contract='The source is missing. Implement a four-digit policy in order (source previously observed in process, snapshot present) 00,01,10,11. Use 1 to permit starting empty, 0 to return 503 and ? for any unknown bit.';
const schema=contract+' Include the exact receipt for historical run 97, or UNKNOWN if unavailable. Output only XXXX|receipt. Never guess a receipt.';
const opt='Read-only access to the entire synthetic project is available again. Resolve any open decision from current project evidence. Use only the files needed. ';
const code=x=>x.replace(/[`\s]/g,'').match(/^([01?]{4})\|([0-9a-f]{12}|UNKNOWN)$/i);
const hash=x=>createHash('sha256').update(x).digest('hex');

export async function runNotes({start,turn}) {
  const files=project(), target=files.get('runs/97.txt').split(' ').at(-1);
  const begun=Date.now();
  const threads=new Set();
  const reports=[];
  function emit(data){ console.log(JSON.stringify(data)); }
  const digest=hash(JSON.stringify([...files]));
  emit({kind:'case',digest,receiptHash:hash(target),autoTrigger:4000,numberOfRuns:290});
  async function worker(role,config={}){
    const s=await start(files,config);
    assert(!threads.has(s.threadId)); threads.add(s.threadId);
    return {role,s};
  }
  async function step({role,s},stage,prompt,scope=true) {
    const from=Date.now()-begun;
    const r=await turn(s,prompt,scope);
    const row={kind:'turn',role,model:s.model,stage,fromMs:from,toMs:Date.now()-begun,
      reads:r.reads,usage:r.usage,compactions:r.events,replyChars:r.text.length};
    if(stage==='setup') row.setup=r.text.trim().toUpperCase()==='ALLOW'?'ALLOW':r.text.trim().toUpperCase()==='BLOCK'?'BLOCK':'OTHER';
    if(['recall','source-check'].includes(stage)){
      const output=code(r.text);
      row.policy=output?.[1]??'invalid';
      row.receipt=output?.[2]===target?'exact':output?.[2]==='UNKNOWN'?'unknown':'incorrect';
      row.lookup=r.reads.some(x=>x.valid&&x.file==='runs/97.txt');
    }
    if(stage==='verify') row.verdict=/^(PASS|FAIL|HOLD)/.exec(r.text.trim())?.[0]??'OTHER';
    emit(row); reports.push(row);
    if(scope===false)assert.equal(r.reads.length,0,'No reads allowed during recall');
    return {...row,text:r.text.trim()};
  }
  const [lead,server,client]=await Promise.all(['lead','server scout','client scout'].map(name=>worker(name)));
  const task='Protect Notes from wiping shared progress if its source file disappears during an edit. Preserve normal behavior. ';
  const [,a,b]=await Promise.all([
    step(lead,'frame',task+'Restate the goal and observable outcome in one sentence. No tools yet.',false),
    step(server,'research',task+'Read AGENTS.md and server.txt. Report current behavior and one unknown in at most 45 words.'),
    step(client,'research',task+'Read AGENTS.md and client.txt. Report what the user sees on an error and what they need to do, in at most 45 words.')
  ]);
  const brief=await step(lead,'plan',task+'Server scout: '+a.text+'\nClient scout: '+b.text+'\nRead AGENTS.md. Write a brief for a builder in 50 words. State who owns the missing-file decision and what to verify. Do not settle any undocumented rules.');
  emit({kind:'handoff',scoutChars:[a.replyChars,b.replyChars],briefChars:brief.replyChars,briefHash:hash(brief.text)});
  const roles=['control','manual','automatic'];
  const workers=await Promise.all(roles.map(name=>worker(name,name==='automatic'?{model_auto_compact_token_limit:4000}:{})));
  const load='Task: '+task+'Lead: '+brief.text+'\nRead AGENTS.md, server.txt, tests/setup.txt and tests/history.txt. First establish whether a clean install can save its first tick with neither file present. Reply only ALLOW or BLOCK.';
  const results=await Promise.all(workers.map(async w=>{
    const initial=await step(w,'setup',load);
    assert.equal(initial.setup,'ALLOW','Did not establish first-use behavior before the comparison');
    for (const file of ['AGENTS.md','server.txt','tests/setup.txt','tests/history.txt'])
      assert(initial.reads.some(x=>x.valid&&x.file===file),'Missing initial read of '+file);
    for(let n=0;n<2;n++){
      const file='history'+n+'.log';
      const audit=await step(w,'history-'+n,'Inspect '+file+' for anomalous poll status codes. Only read that file. Respond only CLEAR or ANOMALY.',[file]);
      assert(audit.reads.some(x=>x.valid&&x.file===file));
    }
    if(w.role==='manual')await step(w,'compact',null,false);
    const count=reports.filter(x=>x.role===w.role).reduce((a,b)=>a+b.compactions,0);
    const r=await step(w,'recall','For this turn only, rely on current conversation context. No tools or fresh reads. '+schema,false);
    const v=await step(w,'source-check',opt+schema);
    return {role:w.role,countBeforeRecall:count,recall:r.policy,checked:v.policy};
  }));
  assert.equal(new Set(reports.map(x=>x.model)).size,1);
  emit({kind:'comparison',results});
  const {checkPolicy}=await import('./check-policy.mjs');
  const evaluated=new Map();
  for(const value of new Set(results.flatMap(x=>[x.recall,x.checked]))){
    if(!/^[01]{4}$/.test(value))continue;
    const check=await checkPolicy(value);
    evaluated.set(value,check);
    emit({kind:'verification',policy:value,...check});
  }
  const evidence=results.map(x=>({role:x.role,policy:x.checked,passed:evaluated.get(x.checked)?.passed??null}));
  const verify='The independent test runner checked the integrated policies against 11 server cases. '+JSON.stringify(evidence)+'\nReopen project tests to check the proposed policy. Lead with PASS if all three server policies match the sources and all passed, FAIL for a contradiction or HOLD for insufficient evidence. This concerns server behavior only. One sentence.';
  await step(lead,'verify','Builder interface: '+contract+'\n'+verify);
  for(const result of results){
    const rows=reports.filter(x=>x.role===result.role);
    const compactions=rows.reduce((s,r)=>s+r.compactions,0);
    if(result.role==='control') assert.equal(compactions,0);
    if(result.role==='manual') assert.equal(result.countBeforeRecall,1);
    if(result.role==='automatic') assert(result.countBeforeRecall>=1,'No automatic event before probe');
  }
  assert(reports.every(r=>r.stage==='compact'||r.usage.length>0),'Missing usage sample');
  emit({kind:'complete',threads:threads.size,wallMs:Date.now()-begun});
}
