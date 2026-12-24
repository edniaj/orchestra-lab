// Replay a fixed, graded submission locally. No model, no new submission or grade.
import {readFileSync,mkdirSync,writeFileSync,appendFileSync} from 'node:fs';
import {join} from 'node:path';
import {cpus,freemem,totalmem} from 'node:os';
import {createHash} from 'node:crypto';
import {performance} from 'node:perf_hooks';
import {loadMission,checkPublic} from '../full_stack/grader.mjs';

const read=name=>readFileSync(join(import.meta.dirname,'../full_stack/results',name),'utf8');
const mission=loadMission('F04');
const original=read('F04-orchestra/result.json');
const {changes,revision}=JSON.parse(original);
const expected=JSON.parse(read('F04-orchestra/grade.json')).public;
const fixed=log=>log.split('\n').filter(row=>row.includes(' ... ok')).sort();
const target=fixed(expected.log);
if(!expected.passed||!target.length||!JSON.parse(read('protocol.json')).packages.some(p=>p.id===mission.id&&p.revision===revision))
  throw Error('Missing verified reference');
const dir=join(import.meta.dirname,'capacity-'+Date.now());
mkdirSync(dir);
const now=()=>performance.now();
const cpu=()=>cpus().map(c=>c.times).reduce(([idle,all],t)=>[idle+t.idle,all+Object.values(t).reduce((a,b)=>a+b,0)],[0,0]);
const rounds=[],levels=[1,2,4,6,8,10],orders=[levels,[10,8,6,4,2,1]];
const setup={stamp:new Date().toISOString(),mission:mission.id,submission:createHash('sha256').update(original).digest('hex'),
  public_checks:target.length,cpu:cpus()[0].model,threads:cpus().length,memory:totalmem(),orders};
writeFileSync(join(dir,'setup.json'),JSON.stringify(setup,null,2));
console.log(dir,setup.cpu,target.length);
const pct=(v,q)=>v.slice().sort((a,b)=>a-b)[Math.ceil(v.length*q)-1];
async function verify(){
  const t=now();
  const {code,output}=await checkPublic(mission,4,changes);
  if(code!==0||JSON.stringify(target)!==JSON.stringify(fixed(output)))throw Error('The same public checks did not pass');
  return Math.round(now()-t);
}
const summary=()=>levels.flatMap(n=>{
  const group=rounds.filter(r=>r.inFlight===n);
  if(!group.length)return [];
  const latencies=group.flatMap(r=>r.ms);
  const wall=group.reduce((s,r)=>s+r.wall,0);
  return [{jobs:n,rounds:group.length,perMinute:+(60000*latencies.length/wall).toFixed(2),p50:pct(latencies,.5),
    p95:pct(latencies,.95),cpu:+(group.reduce((s,r)=>s+r.cpu*r.wall,0)/wall).toFixed(1),freeGiB:+(Math.min(...group.map(r=>r.free))/2**30).toFixed(1)}]
});
console.log('warmup',await verify());
for(const [i,order] of orders.entries())for(const inFlight of order){
  const [idle,all]=cpu(),start=now();
  let free=freemem();
  const timer=setInterval(()=>{free=Math.min(free,freemem())},300);
  try {
    const ms=await Promise.all(Array.from({length:inFlight},verify));
    const wall=Math.round(now()-start),[endIdle,endAll]=cpu();
    const row={round:i+1,inFlight,ms,wall,free,cpu:+(100*(1-(endIdle-idle)/(endAll-all))).toFixed(1)};
    rounds.push(row);
    appendFileSync(join(dir,'rounds.jsonl'),JSON.stringify(row)+'\n');
    writeFileSync(join(dir,'summary.json'),JSON.stringify(summary(),null,2));
    console.log(i+1,inFlight,wall,+(60000*inFlight/wall).toFixed(2),'checks/min',row.cpu+'% CPU');
  } finally {clearInterval(timer)}
}
console.table(summary());
