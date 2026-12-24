// One owner request. The research lead controls questions and handoff content.
// The host schedules workers and integrates the two expressions mechanically.
import {createHash, randomInt} from 'node:crypto';
import {approaches} from '../stress.mjs';
import {gradeDigest} from './digest-grade.mjs';

const hash=s=>createHash('sha256').update(s).digest('hex');
export const request='Fix the forecast digest. When I replay an old day I see figures we didn’t know yet, and retrying the digest can email the same alert twice. Keep the chart and email consistent. Preserve existing behavior where it still makes sense.';
const interfaces={
  select:'Replace select(published, imported, cutoff, withdrawn, fallback, fallbackWithdrawn). Output labels LATEST, PREVIOUS, EMPTY.',
  send:'Replace send(available, changed, muted, failed, confirmed, sameDay, sameSource). Output labels SEND, SKIP.'
};
const project=new Map(Object.entries({
  'AGENTS.md':'Forecasts. Start at map.md. Current contracts and regression tests govern. Older material is for background. Preserve supported client behavior. Day values are integers.',
  'map.md':'digest.js builds the chart and email. Two extension points in selection.js and dispatch.js. Current tests are indexed in checks.md. Operator decisions in ops/index.md. Background in old-design.md and style.md.',
  'digest.js':'const choice = select(row.published,row.imported,day,row.withdrawn,row.fallback,row.fallbackWithdrawn); const chart = resolve(choice); const action=send(choice !== "EMPTY", delta(chart), settings.muted, validation.failed, receipt.confirmed, receipt.day===day, receipt.source===chart?.source); if (action==="SEND") outbox.enqueue(chart); return chart;',
  'selection.js':'// defect report 72. replacement returns a source key. published, imported and cutoff are day numbers, all flags are boolean. fallback is an already eligible previous record, subject to later retraction.\nfunction select(published, imported, cutoff, withdrawn, fallback, fallbackWithdrawn){ return published <= cutoff ? "LATEST" : fallback ? "PREVIOUS" : "EMPTY" }',
  'dispatch.js':'// The first four arguments are booleans. Receipt fields are boolean projections. They may be stale.\nfunction send(available, changed, muted, failed, confirmed, sameDay, sameSource){return available && changed && !muted && !failed ? "SEND" : "SKIP"}',
  'checks.md':'Charts in tests/chart.txt. Mail in tests/mail.txt. Rollover and late corrections are governed by current operations guidance.',
  'tests/chart.txt':'A chart takes the newest eligible forecast. Never show a forecast published after the cutoff. Publication exactly on the cutoff is OK. A withdrawn newest record is ineligible. If the newest fails any eligibility check, fall back to the previous eligible source or show an empty chart.',
  'tests/mail.txt':'A chart still renders on a muted or failed job. No mail for an empty chart, unchanged data, muted settings or a failed validation job. Otherwise mail the chosen chart unless that alert was delivered. changed includes corrections to provenance even if numbers agree.',
  'ops/index.md':'Current release R7. Backfill and retraction policy in ops/backfill.md. Delivery identity in ops/receipt.md. These apply to interactive and batch jobs. The R5 design was retired.',
  'ops/backfill.md':'R7. Never show a record until its import day, even if an older publication date was printed on it. The day it lands counts. The previous slot is cleared for historical use unless fallbackWithdrawn is true. A retracted fallback never appears. That flag is irrelevant to a usable newest record.',
  'ops/receipt.md':'R7. Only a confirmed receipt on the requested day for the same source blocks a send. Attempts are not confirmations. A different source on that day may need its own alert. A receipt for an earlier day cannot suppress today.',
  'old-design.md':'Archived R5. Publication alone controls historical display. A receipt on this date suppresses all mail. Use next-older data without checking for retraction.',
  'style.md':'Shared currency formatter. Fold labels on narrow layouts. This module does not select forecasts or deliver messages.'
}));
export const revision=hash(JSON.stringify([...project]));
export const paths=[...project.keys()];
export async function digestMethods(){
  const methods=await approaches();
  methods.direct='Inspect the project directly, then pass your findings to the implementation team.';
  methods.pstack=methods.pstack.replace('The harness has assigned both audits to separate helpers. Use their reports.', 'Frame two independent investigations for the host to dispatch. Use their reports.');
  return methods;
}
const emit=row=>console.log(JSON.stringify(row));
const grammar='Return only ONE JavaScript expression, quoted labels, bare fields, boolean literals, parentheses, !, &&, ||, ===, !==, <=, >=, <, >, ternary allowed. No statements, markdown or property access.';
const clean=text=>text.trim().replace(/^\x60{3}(?:json|js|javascript)?\s*/i,'').replace(/\x60{3}$/,'').trim();

export async function runDigest({start,turn}){
  const methods=await digestMethods();
  const scouts=process.argv.includes('--scouts');
  const order=Object.keys(methods).filter(k=>!scouts||!['direct','ryan'].includes(k));
  for(let i=order.length-1;i>0;i--){const j=randomInt(i+1);[order[i],order[j]]=[order[j],order[i]]}
  const began=Date.now(),sessions=new Set();
  const manifest={type:'digest',request,revision,order,methods:Object.fromEntries(order.map(k=>[k,hash(methods[k])]))};
  if(scouts)manifest.scouts=2;
  emit(manifest);
  async function run(role){
    const user='Owner request: '+request+'\nProject revision '+revision.slice(0,12)+'. All workers have the same read-only project, starting at AGENTS.md. The host owns scheduling and testing. No contact with owner.';
    async function step(stage,prompt,thread){
      const from=Date.now()-began;
      if(!thread){
        thread=await start(new Map(project),{},scouts&&stage==='scope');
        if(sessions.has(thread.threadId))throw Error('Duplicated worker');
        sessions.add(thread.threadId);
      }
      const {usage,events,reads,text}=await turn(thread,prompt,true);
      if(!usage.length)throw Error('Missing telemetry');
      const output=clean(text);
      emit({type:'turn',role,stage,from,to:Date.now()-began,model:thread.model,usage,events,reads,output});
      return {thread,output};
    }
    const lead=user+'\nResearch method for this lead only:\n'+methods[role]+'\nThe common output format below supersedes prose templates. Local research only.';
    let thread,reports=[];
    if(!['direct','ryan'].includes(role)){
      const spec=scouts?'Read project guidance and split the research into exactly two independent questions of your choice. The host will assign each to a fresh scout in parallel and return both results to you. Return only a JSON array of two plain strings.':
        'Read project guidance and scope the work. The host accepts a JSON array of up to two independent research questions (plain strings). It will run one fresh scout per question in parallel and return the results to you. You may return [] to investigate directly. Output only that JSON array.';
      const plan=await step('scope',lead+'\n'+spec);
      thread=plan.thread;
      const questions=JSON.parse(plan.output);
      if(!Array.isArray(questions)||questions.length>2||(scouts&&questions.length!==2)||questions.some(q=>typeof q!=='string'||!q.trim()))throw Error('Invalid research plan');
      reports=await Promise.all(questions.map(async(q,i)=>(await step('scout'+i,user+'\nInvestigate only this question: '+q+'\nReport decisive facts, paths, method, revision, coverage and gaps in at most 110 words.')).output));
    }
    const evidence=thread?'Scout results from the host:\n'+reports.join('\n')+'\nComplete your research.':lead+'\nResearch directly in this thread.';
    const handoff=await step('lead',evidence+'\nThe host will run a select builder and a send builder concurrently. Give them ONE shared brief with the relevant findings, constraints, unresolved issues and source paths, up to 180 words. No code.',thread);
    const output={};
    await Promise.all(Object.entries(interfaces).map(async([stage,contract])=>{
      const result=await step(stage,user+'\nThe research lead sent this brief:\n'+handoff.output+'\nYour part of the patch: '+contract+' You may reopen project evidence when needed. '+grammar);
      output[stage]=result.output;
    }));
    emit({type:'graded',role,...gradeDigest(output)});
  }
  // Limit simultaneous inference while keeping both builders concurrent per team.
  for(let i=0;i<order.length;i+=2){
    const group=order.slice(i,i+2);
    const results=await Promise.allSettled(group.map(run));
    results.forEach((result,k)=>{
      if(result.status==='rejected'){
        emit({type:'stopped',role:group[k],reason:String(result.reason).slice(0,160)});
        process.exitCode=1;
      }
    });
  }
  emit({type:'end',duration:Date.now()-began,threads:sessions.size});
}
