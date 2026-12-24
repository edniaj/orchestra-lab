// Measure the Windows grader only. No model request, project mutation or hidden suite.
import {writeFileSync,readFileSync} from 'node:fs';
import {performance} from 'node:perf_hooks';
import {cpus,freemem,totalmem} from 'node:os';
import {check} from './run.mjs';
import {inputs} from './protocol.mjs';
const [receipt,file]=process.argv.slice(2);
if(!receipt || !file) throw Error('Provide C1 controls.json and a new output file');
const controls=JSON.parse(readFileSync(receipt,'utf8'));
const row={mission:'C1',method:'codex',repo_setup:'original'};
const {project}=inputs(row);
const expected=controls.public.slice().sort().join('\n');
async function call(){
  const start=performance.now();
  const result=await check(row,project,[],false,'pilotapp',controls.image);
  if(!result.passed || result.phases[0].checks.map(c=>c.check_id).sort().join('\n')!==expected)
    throw Error('Unexpected public result');
  return Math.round(performance.now()-start);
}
const rounds=[];
const warmup=await call();
for(const [rep,levels] of [[1,[1,2,4,6,8]],[2,[8,6,4,2,1]],[3,[4,1,8,2,6]]]){
  for(const count of levels){
    const start=performance.now();
    const elapsed=await Promise.all(Array.from({length:count},call));
    const wall=Math.round(performance.now()-start);
    rounds.push({rep,count,elapsed,wall,free:freemem()});
    console.log(rep,count,wall);
  }
}
const summary=[];
for(const count of [1,2,4,6,8]){
  const group=rounds.filter(r=>r.count===count);
  const latencies=group.flatMap(r=>r.elapsed).sort((a,b)=>a-b);
  const rate=1000*latencies.length/group.reduce((tot,r)=>tot+r.wall,0);
  summary.push({count,rate,median_ms:latencies[Math.floor(latencies.length/2)],
    p95_ms:latencies[Math.ceil(latencies.length*.95)-1]});
}
const result={stamp:new Date().toISOString(),image:controls.image,logical_cpus:cpus().length,
  memory:totalmem(),warmup,rounds,summary};
writeFileSync(file,JSON.stringify(result,null,2)+'\n',{flag:'wx'});
console.log(summary);
