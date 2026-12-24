import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {pin,sha,tools,view,project,corpusHash} from './source.mjs';
import {normalMethods} from '../normal.mjs';
const send=x=>console.log(JSON.stringify(x));
export const plan=[
  ['forms','default'],['orm','early'],['joint','default'],
  ['forms','early'],['orm','default'],['joint','early']
];
const focus={
  forms:['disabled date value on redisplay','change tracking of a disabled file field'],
  orm:['chained slicing of an unevaluated queryset','per-parent sliced prefetch'],
  joint:['all form symptoms','all database symptoms']
};
export async function scenario(corpus,block){
  const [task,condition]=plan[block];
  const {files,counts,cases}=project(corpus,task);
  const request=cases.map(c=>c.request).join('\n\n');
  const size=cases.length*2;
  const issue='Production support ticket against a local Django source snapshot.\n'+request+'\nThe regressions are in the framework. Inspect current sources and relevant tests. Do not change tests. Host applies the submitted changes and runs the test suites once. No user follow-up.';
  const instructions=await normalMethods(true);
  const writer=instructions.writer.replace('The request below is for your successor. Do not use its two-line format.','Prepare the next worker to repair the ticket. Include decisive code and line references.');
  const dex=instructions.dex.replace('Use the two-line format below.','Return the requested patch format.');
  const output='The repair budget is exactly '+size+' distinct single-line replacements. Return only a JSON array with '+size+' objects, each with file (repo-relative Python source path), line (one-based integer from the snapshot), and replacement (entire corrected Python line without its line number). The host preserves indentation. No markdown or explanation.';
  const methods={codex:'',ryan:instructions.ryan,ours:instructions.ours,pstack:instructions.pstack,dex,writer};
  const order=['codex','ryan','ours','pstack','dex'].sort((a,b)=>sha('orchestra-09/'+block+'/'+a).localeCompare(sha('orchestra-09/'+block+'/'+b)));
  const trigger=condition==='early'?18500:null;
  const config=trigger===null?{}:{model_auto_compact_token_limit:trigger};
  const fixture={type:'trial',task,condition,block,trigger,order,pin,corpusHash,counts,caseHashes:cases.map(c=>sha(JSON.stringify(c))),driver:sha(readFileSync(import.meta.filename)),toolDriver:sha(readFileSync(new URL('../../../verify/compaction.mjs',import.meta.url))),sourceDriver:sha(readFileSync(new URL('source.mjs',import.meta.url))),methods:Object.fromEntries(Object.entries(methods).map(([k,v])=>[k,sha(v)]))};
  return {task,files,config,fixture,issue,methods,output};
}
export async function runDjango({start,turn}){
  const i=process.argv.indexOf('--django');
  const {task,files,config,fixture,issue,methods,output}=await scenario(process.argv[i+1],Number(process.argv[i+2]));
  const sessions=new Set(),began=Date.now();
  send(fixture);
  async function worker(role,prompt,source=files){
    const from=Date.now()-began;
    try{
      const workspace={tools,lookup:(name,args)=>view(source,name,args)};
      const s=await start(workspace,config);
      assert(!sessions.has(s.threadId));sessions.add(s.threadId);
      const r=await turn(s,prompt);
      const reply=r.text.trim();
      send({type:'turn',role,model:s.model,from,to:Date.now()-began,prompt,reads:r.reads,events:r.events,usage:r.usage,reply});
      return reply;
    }catch(err){
      send({type:'stopped',role,from,to:Date.now()-began,reason:String(err).slice(0,210)});
      process.exitCode=1;
      return '';
    }
  }
  const reports=await Promise.all(['east','west'].map((k,j)=>worker(k,issue+'\nInvestigate only '+focus[task][j]+'. Read-only research at snapshot '+pin.slice(0,10)+' with local regressions. Give a brief report of findings, exact source lines, method, coverage, remaining uncertainty and relevant tests. Limit 135 words. Do not submit a patch.')));
  const shared='Two parallel agents researched independent questions on this exact snapshot. Their reports follow. Check decisive evidence as needed.\n'+reports.join('\n');
  const run=async role=>{
    if(role==='dex'){
      const note=await worker('writer',[issue,methods.writer,shared].join('\n'));
      const next=new Map(files);
      next.set('progress.md',note);
      return worker('dex',[issue,methods.dex,output].join('\n'),next);
    }
    return worker(role,[issue,methods[role],['ours','pstack'].includes(role)?shared:'',output].filter(Boolean).join('\n'));
  };
  // The scheduler can have at most four active model calls per block.
  for(let j=0;j<fixture.order.length;j+=4)await Promise.all(fixture.order.slice(j,j+4).map(run));
  send({type:'end',threads:sessions.size,duration:Date.now()-began});
}
