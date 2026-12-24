// One owner request per task. The same host runs each method with a fresh workspace.
// Only a small, strictly parsed expression crosses into the application simulator.
import assert from 'node:assert/strict';
import {createHash,randomInt} from 'node:crypto';
import {approaches} from '../stress.mjs';
import {parse} from './parse.mjs';
import {grade} from './grade.mjs';
const sha=s=>createHash('sha256').update(s).digest('hex');
const tasks={
  notes:{
    request:'Fix shared Notes so a missing or broken file cannot wipe earlier progress. Keep existing user journeys working.',
    fields:'exists valid seen snapshot',labels:'MERGE HOLD CREATE',
    code:'The current rule always starts a blank checklist when the file is absent. MERGE edits an existing valid file. HOLD blocks an edit and preserves the backup. CREATE creates an empty file and applies the first edit. exists and valid refer to the source, seen records an earlier observation of it during this process, snapshot records prior use even after restart.',
    checks:'First use: neither file, no prior use => the first save succeeds. Never reset established data. If the source exists ignore first-use flags, block corrupted data. If absent, valid may be a stale flag. Source restoration resumes normal merges.'
  },
  tracker:{
    request:'Correct historical forecasts so that a chart never uses information the app could not have known at the cutoff. Preserve the fallback.',
    fields:'published imported cutoff withdrawn previous',labels:'LATEST PREVIOUS EMPTY',
    code:'published, imported and cutoff are inclusive integer days in the same time zone. withdrawn says the latest revision was invalidated. previous means an older eligible forecast is on file. Existing implementation compares only publication day. LATEST shows the new revision, PREVIOUS shows the older one and EMPTY has no forecast.',
    checks:'Show the newest eligible revision. Data only becomes knowable once both public and received. Same-day imports count. Withdrawn revisions are ineligible. A late, withdrawn or future revision must never displace a usable older one. Missing eligible history means no forecast.'
  },
  delivery:{
    request:'Stop our dashboard from claiming that the requested report arrived just because a build passed. Keep the existing failed-build alert.',
    fields:'build ran receipt matched day target',labels:'VERIFIED FAILED UNVERIFIED',
    code:'build means compilation succeeded. ran means this job executed. receipt confirms arrival, matched confirms actual content matches. day is the delivery receipt day and target the requested day. Both are numeric. FAILED triggers a build alert. VERIFIED credits delivery. UNVERIFIED withholds credit.',
    checks:'Build failure always raises the alert, even when older success signals are present. A successful compile alone is insufficient. The job must have run and the correct content must arrive on the exact requested day. Stale or missing receipts, wrong content, and partial evidence never count. Do not alert on incomplete delivery evidence alone.'
  }
};
const send=x=>console.log(JSON.stringify(x));
export async function runJobs({start,turn}){
  const prompts=await approaches(),job=process.argv.at(-1),def=tasks[job];
  assert(def,'Choose notes, tracker or delivery');
  const files=new Map([['AGENTS.md','Read-only synthetic codebase. Source: feature.md. Required behavior and compatibility: regression.md. Preserve both. Return the patch to the host, never edit files.'],['feature.md',def.code],['regression.md',def.checks]]);
  const order=Object.keys(prompts);
  for(let i=order.length-1;i>0;i--){const j=randomInt(i+1);[order[i],order[j]]=[order[j],order[i]];}
  const started=Date.now();
  const rev=sha(JSON.stringify([...files]));
  const request=def.request+'\nCode interface: replace the decision function body with ONE JavaScript expression using the bare fields '+def.fields+' and quoted output labels '+def.labels+'. Only ternaries, parentheses, !, &&, ||, ===, !==, <=, >=, <, >, true, false allowed. No objects, property access, statements or markdown. Return expression only. The host tests the code. No follow-up questions.';
  send({type:'job',job,request,order,rev,instructions:Object.fromEntries(order.map(k=>[k,sha(prompts[k])]))});
  const workers=new Set(),models=new Set();
  async function step(role,prompt,access){
    const startMs=Date.now()-started;
    const s=await start(new Map(files),{model_auto_compact_token_limit:3650});
    models.add(s.model);workers.add(s.threadId);
    const v=await turn(s,prompt,access);
    const metrics={type:'turn',role,job,model:s.model,usage:v.usage,events:v.events,reads:v.reads,startMs,endMs:Date.now()-started,chars:v.text.length};
    assert(v.usage.length);
    return {metrics,reply:v.text.trim()};
  }
  const helpers=await Promise.all(['feature.md','regression.md'].map(async name=>{
    const r=await step(name,def.request+'\nRead only the file whose exact relative path is '+name+'. Pass that bare filename to read_file. Method: read this whole file once. Return source name and decisive facts and limitations for the engineer, in 55 words. No code.',[name]);
    const valid=r.metrics.reads.some(x=>x.file===name&&x.valid);
    send({...r.metrics,valid,sha:sha(r.reply)});
    assert(valid);
    return r.reply;
  }));
  await Promise.all(order.map(async role=>{
    const parallel=['ours','dex','pstack'].includes(role);
    const evidence=parallel?'Independent researchers inspected the two feature files at this revision. Their reports:\n'+helpers.join('\n'):'Perform research in your own thread.';
    const r=await step(role,'Use the following method for the RESEARCH phase only. Parallel work when applicable is already completed by the host. After research implement the requested patch.\n'+prompts[role]+'\n'+evidence+'\nRead AGENTS.md and inspect the project as needed. User request:\n'+request,true);
    let result,expression;
    try{
      const decide=parse(r.reply,def.fields.split(' '));
      expression=r.reply;
      result=grade(job,decide);
    }catch{
      const expected=grade(job,()=>null);
      result={total:expected.total,passed:0,failures:['invalid patch']};
    }
    send({...r.metrics,expression,passed:result.passed,total:result.total,failureCount:result.failures.length,example:result.failures[0]});
  }));
  assert.equal(models.size,1);assert.equal(workers.size,7);
  send({type:'complete',job,durationMs:Date.now()-started});
}
