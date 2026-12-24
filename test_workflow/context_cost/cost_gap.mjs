// Offline explanation of the original matched Codex arms. No participant calls.
// Run node test_workflow/context_cost/cost_gap.mjs to regenerate the two CSVs.
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync} from 'node:fs';
import {auditStudy} from './cache_audit.mjs';

const read=name=>readFileSync(new URL('../full_stack/results/'+name,import.meta.url),'utf8');
// Standard equivalents only. Rates per 1M on 24 Dec 2026, not a billing statement.
// https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business
const rates={uncached:200,cached:10,output:1000};
const credits=({uncached,cached,output})=>(uncached*rates.uncached+cached*rates.cached+output*rates.output)/1e6;

export function lengths(events) {
  const previous=new Map();
  let opening=0,growth=0,residual=0,following=0,near=0;
  for(const e of events){
    if(e.kind==='compaction'||e.kind==='meter-issue')throw Error('Continuity required');
    if(e.kind!=='usage')continue;
    const last=previous.get(e.worker);
    if(last===undefined) opening+=e.input-e.cached;
    else{
      // An exact accounting identity, even if a response is reused or the prefix
      // is shorter than before. Neither term identifies which text was cached.
      growth+=e.input-last;
      residual+=last-e.cached;
      following++;
      if(last-e.cached===3)near++;
    }
    previous.set(e.worker,e.input);
  }
  return {opening,growth,residual,following,near};
}

export function report(){
  const data=auditStudy(), overall=data.filter(e=>e.mission==='ALL');
  const grouped={};
  for(const t of overall){
    const parts={};
    for(const r of data.filter(e=>e.arm===t.arm&&e.mission!=='ALL')){
      const es=read(r.mission+'-'+r.arm+'/events.jsonl').trim().split(/\r?\n/).map(JSON.parse);
      const s=lengths(es);
      assert.equal(s.opening+s.growth+s.residual,r.uncached_input);
      for(const [k,v] of Object.entries(s))parts[k]=(parts[k]??0)+v;
    }
    grouped[t.arm]={...parts,uncached:t.uncached_input,cached:t.cached_input,output:t.team_output};
  }
  const {codex:c,orchestra:o}=grouped;
  const gap=credits(o)-credits(c);
  const totals=Object.entries(rates).map(([category,rate])=>{
    const extra=o[category]-c[category],amount=extra*rate/1e6;
    return {category,codex:c[category],orchestra:o[category],extra,rate,
      extra_standard_credits:amount,percent_of_extra_credits:+(100*amount/gap).toFixed(2)};
  });

  // Following input is assigned to the preceding activity and output to the
  // action that emitted it. A whole request includes earlier history as well.
  const rows=new Map();
  for(const line of read('call_usage.csv').trim().split(/\r?\n/).slice(1)){
    const [slot,activity,calls,input,cached,uncached,emissions,output]=line.split(',');
    const arm=slot.slice(4);
    assert.ok(Object.hasOwn(grouped,arm));
    assert.equal(+input,+cached+ +uncached);
    if(!rows.has(activity))rows.set(activity,{activity,calls:0,cached:0,uncached:0,emissions:0,output:0});
    const r=rows.get(activity);
    for(const [key,value] of Object.entries({calls,cached,uncached,emissions,output}))
      r[key]+=(arm==='codex'?-1:1)*Number(value);
  }
  const activity=[...rows.values()].map(r=>({...r,extra_standard_credits:credits(r)}))
    .sort((a,b)=>b.extra_standard_credits-a.extra_standard_credits);
  for(const t of totals) assert.equal(activity.reduce((n,r)=>n+r[t.category],0),t.extra);
  assert.ok(Math.abs(activity.reduce((n,r)=>n+r.extra_standard_credits,0)-gap)<1e-8);
  return {grouped,totals,activity};
}
if(import.meta.main){
  const {grouped,totals,activity}=report();
  for(const [name,rows] of Object.entries({cost_gap:totals,activity_gap:activity})){
    writeFileSync(new URL(name+'.csv',import.meta.url),
      [Object.keys(rows[0]),...rows.map(Object.values)].map(row=>row.join(',')).join('\n')+'\n');
  }
  console.table(grouped);
  console.table(totals);
}
