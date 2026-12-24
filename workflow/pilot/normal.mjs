// Default Codex base instructions, default compaction, same read-only tool in every arm.
import {randomBytes,randomInt,createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {make,current,approaches} from './stress.mjs';
const hash=s=>createHash('sha256').update(s).digest('hex');
const emit=x=>console.log(JSON.stringify(x));
export async function normalMethods(extended=false){
  const {ours,pstack,ryan,dex}=await approaches();
  const methods={codex:'',split:'',ours,pstack};
  if(!extended)return methods;
  const body=readFileSync(new URL('./reference/humanlayer-skills/plugins/rpi/skills/rpi/references/create-design-discussion/process.md',import.meta.url),'utf8');
  const recovery=body.slice(body.indexOf('## 1.'),body.indexOf('## 3.')).trim();
  assert(recovery.includes('Fill Research Gaps'));
  return {...methods,ryan,writer:dex+'\nReturn only a progress.md handoff of at most 130 words for a fresh session. Preserve goal, approach, steps, facts with evidence paths, gaps and next action. The host saves it. The request below is for your successor. Do not use its two-line format.',dex:recovery+'\nRead progress.md from the previous session and finish this request. Use the two-line format below.'};
}
export async function runNormal({start,turn}){
  const {files,slices,selected,revised,state}=make();
  const next='release-'+randomBytes(4).toString('hex')+'.csv';
  files.set('AGENTS.md','Protect existing checklists, allow clean first use. Historical exports have a validation column. Only active.txt names the current register. A missing tenant lacks authority. C creates, R restores. A current decision needs its exact receipt. Hold if no authority, never substitute an older receipt.');
  files.set('active.txt','The current register is '+next+'. Earlier registers expired.');
  files.set(next,current(revised.filter(r=>r.action!=='?')));
  const prompt='Audit both historical exports east.csv and west.csv for unsigned records, then decide which checklists to create or restore today. Protect prior progress. Read AGENTS.md. Old handoff, possibly stale: '+selected.map(r=>r.id+' '+r.action+':'+r.proof).join(', ')+'. Give exactly two lines and no explanation. First line all unsigned tenant IDs separated by spaces. Second line one operation:receipt per tenant in the order '+selected.map(r=>r.id).join(' ')+', separated by spaces. Example C:12aa56fa or R:456bde01. For a hold use ?:?.';
  const extended=process.argv.includes('--handoff');
  const methods=await normalMethods(extended),order=Object.keys(methods).filter(k=>k!=='writer');
  for(let i=order.length-1;i>0;i--){const j=randomInt(i+1);[order[i],order[j]]=[order[j],order[i]]}
  const fixture={type:'normal',order,prompt,next,selected,revised,state,slices:slices.map(s=>[s.name,s.rev,s.issue]),
    instructions:Object.fromEntries(Object.entries(methods).map(([k,v])=>[k,hash(v)]))};
  emit(fixture);
  const since=Date.now(),sessions=new Set();
  async function read(role,text,allowed=true,source=files){
    const from=Date.now()-since;
    const worker=await start(new Map(source));
    assert(!sessions.has(worker.threadId));sessions.add(worker.threadId);
    const result=await turn(worker,text,allowed);
    const row={type:'turn',role,model:worker.model,from,to:Date.now()-since,events:result.events,usage:result.usage,reads:result.reads,reply:result.text.trim()};
    emit(row);
    return row;
  }
  const reports=await Promise.all(slices.map(async s=>{
    const file=s.name+'.csv';
    const r=await read(s.name,'Read '+file+' only. Inspect all 160 rows for UNSIGNED records. Return the file name, count of rows inspected and all unsigned tenant IDs in one line. No commentary.',[file]);
    return file+' revision '+s.rev+' — '+r.reply;
  }));
  const findings='The host assigned two independent readers, one per historical export. These are their reports for the current snapshot:\n'+reports.join('\n');
  async function run(role){
    if(role==='dex'){
      const writer=await read('writer',[methods.writer,findings,prompt].join('\n'));
      const incoming=new Map(files);
      incoming.set('progress.md',writer.reply);
      return read(role,[methods.dex,prompt].join('\n'),true,incoming);
    }
    return read(role,[methods[role],['codex','ryan'].includes(role)?'':findings,prompt].filter(Boolean).join('\n'));
  }
  for(let i=0;i<order.length;i+=4)await Promise.all(order.slice(i,i+4).map(run));
  emit({type:'end',threads:sessions.size,duration:Date.now()-since});
}
