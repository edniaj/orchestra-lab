// Descriptive follow-up for the two Codex arms. Does not invoke models or affect grading.
import {readFileSync,existsSync,renameSync,writeFileSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';
const root=join(import.meta.dirname,'results');
const arms=['codex','orchestra'];
const read=f=>readFileSync(join(root,f),'utf8');
const usage=[],overlap=[];
const writes=new Set(['write_file','edit_file','delete_file']);
const category=tool=>{
  if(!tool) return 'response';
  if(tool.path?.startsWith('exchange/test_')) return writes.has(tool.tool)?'write_test':'read_test';
  if(writes.has(tool.tool)) return 'write_implementation';
  if(tool.tool==='read_file'&&tool.path?.endsWith('.md'))return 'read_record';
  return tool.tool;
};
const total=(xs,column)=>xs.reduce((n,r)=>n+r[column],0);

for(const {id} of JSON.parse(read('protocol.json')).packages){
  if(!arms.every(arm=>existsSync(join(root,id+'-'+arm,'result.json'))))continue;
  for(const arm of arms){
    const slot=id+'-'+arm;
    const events=read(slot+'/events.jsonl').trim().split('\n').filter(Boolean).map(JSON.parse);
    const workers=new Map(),paths=new Map(),counts=new Map(),roles=new Map();
    for(const e of events)if(e.workerId&&e.role)roles.set(e.workerId,e.role.split('-')[0]);
    function entry(activity){
      if(!counts.has(activity))counts.set(activity,{slot,activity,following_calls:0,following_input:0,
        following_cached:0,following_uncached:0,emitting_calls:0,emitted_output:0});
      return counts.get(activity);
    }
    for(const e of events){
      if(!e.tool&&e.kind!=='usage')continue;
      const id=e.workerId??e.worker;
      assert.ok(id,'Missing worker for '+slot);
      if(!workers.has(id))workers.set(id,{pending:[],last:'opening'});
      const worker=workers.get(id);
      if(e.tool){
        worker.pending.push(e);
        if(e.tool==='read_file'&&e.path&&!e.failed){
          if(!paths.has(e.path))paths.set(e.path,new Set());
          paths.get(e.path).add(id);
        }
        continue;
      }
      // The event identifies a tool request. Its result enters a later model call.
      // Treat ambiguous groupings separately. No transcript or hidden reasoning is needed.
      if(!e.input&&!e.output)continue;
      const input=entry(worker.last);
      input.following_calls++;
      input.following_input+=e.input;
      input.following_cached+=e.cached;
      input.following_uncached+=e.input-e.cached;
      const action=worker.pending.length>1?'multiple_tools':category(worker.pending[0]);
      const output=entry(action);
      output.emitting_calls++;
      output.emitted_output+=e.output;
      worker.last=action;
      worker.pending=[];
    }
    const meters=events.filter(e=>e.kind==='usage'), rows=[...counts.values()];
    for(const [a,b] of [['input','following_input'],['cached','following_cached'],['output','emitted_output']]){
      assert.equal(total(meters,a),total(rows,b),slot+' '+a);
    }
    usage.push(...rows);
    const shared=(predicate)=>[...paths.values()].map(s=>[...s].map(id=>roles.get(id))).filter(predicate).length;
    overlap.push({slot,workers:workers.size,distinct_paths:paths.size,
      multi_worker_paths:[...paths.values()].filter(set=>set.size>1).length,
      multi_worker_excluding_verify:shared(r=>r.filter(x=>x!=='verify').length>1),
      research_and_build:shared(r=>r.some(x=>x==='research'||x==='researcher')&&r.includes('build')),
      multiple_builders:shared(r=>r.filter(x=>x==='build').length>1),
      multiple_research_helpers:shared(r=>r.filter(x=>x==='researcher').length>1),
      list_skills:events.filter(e=>e.tool==='list_skills').length,
      large_skill_lists:events.filter(e=>e.tool==='list_skills'&&e.chars>=10000).length,
      read_skill:events.filter(e=>e.tool==='read_skill').length,
      compactions:events.filter(e=>e.kind==='compaction').length,
      unmatched_tools:[...workers.values()].reduce((n,w)=>n+w.pending.length,0)});
  }
}
for(const [name,rows] of [['call_usage',usage],['read_overlap',overlap]]){
  if(!rows.length)continue;
  const path=join(root,name+'.csv'),tmp=path+'.'+process.pid+'.tmp';
  const fields=Object.keys(rows[0]);
  const csv=[fields.join(','),...rows.map(r=>fields.map(k=>r[k]).join(','))].join('\n')+'\n';
  writeFileSync(tmp,csv);renameSync(tmp,path);
}
console.log(overlap.length/2+' paired Codex missions, '+total(usage,'following_calls')+' usage records reconciled.');
