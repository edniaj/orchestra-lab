// Match only immutable, short Markdown records to the exact numbered tool result.
// The archived logs retain lengths, not payloads. Require all alternative proper
// subranges (and the past-EOF message) to have a different length.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync,writeFileSync} from 'node:fs';
import {bundle} from '../full_stack/study.mjs';
import {loadMission} from '../full_stack/grader.mjs';
import {assertEditable} from '../full_stack/codex.mjs';
import {workspaceTools} from '../../orchestra/tools.mjs';

const read=path=>readFileSync(new URL('../full_stack/'+path,import.meta.url));
export async function documentReads(){
  const bytes=read('results/protocol.json');
  const sha=b=>createHash('sha256').update(b).digest('hex');
  assert.equal(sha(bytes),'8b16d83f76879457b67167062b98836ec95edf0591076f42a3e0cee9adede100');
  const {packages,hashes}=JSON.parse(bytes);
  for(const name of ['./codex.mjs','./study.mjs','./grader.mjs','../../orchestra/tools.mjs'])
    assert.equal(sha(read(name)),hashes[name]);
  const rows=[];
  for(const {id,revision} of packages){
    const pkg=bundle(loadMission(id));
    assert.equal(pkg.revision,revision);
    const {call}=workspaceTools({files:pkg.files});
    const matched=new Map();
    for(const arm of ['codex','orchestra']){
      const events=read('results/'+id+'-'+arm+'/events.jsonl').toString().trim().split(/\r?\n/).map(JSON.parse);
      const readers=new Map();
      for(const e of events){
        if(e.tool!=='read_file'||e.failed||!e.path?.endsWith('.md'))continue;
        const path=e.path;
        if(!matched.has(path)){
          assert.throws(()=>assertEditable(pkg.files,path));
          const output=await call('read_file',{path});
          const lines=output.split('\n');
          assert.ok(lines.length<=200&&output.length<16336&&output.length>'No lines at that range.'.length);
          assert.ok(lines.every((s,i)=>s.startsWith((i+1)+' ')&&!s.endsWith('… [truncated]')));
          matched.set(path,output.length);
        }
        assert.equal(e.chars,matched.get(path),id+' '+arm+' '+path);
        const workers=readers.get(path)??new Set();
        const visit=workers.has(e.workerId)?'same_worker':workers.size?'another_worker':'first';
        rows.push({id,arm,path,worker:e.workerId,role:e.workerId.split('-')[0],visit,chars:e.chars});
        workers.add(e.workerId);readers.set(path,workers);
      }
      if(arm==='codex') assert.deepEqual([...readers.keys()].sort(),[...matched.keys()].sort());
      else assert.deepEqual([...readers.keys()].sort(),rows.filter(r=>r.id===id&&r.arm==='codex'&&r.visit==='first').map(r=>r.path).sort());
    }
  }
  return rows;
}
if(import.meta.main){
  const rows=await documentReads();
  const csv=[Object.keys(rows[0]),...rows.map(Object.values)].map(row=>row.map(v=>JSON.stringify(v)).join(',')).join('\n');
  writeFileSync(new URL('record_reads.csv',import.meta.url),csv+'\n');
  console.log(Object.fromEntries(Object.entries(Object.groupBy(rows,r=>r.arm+' '+r.visit)).map(([k,a])=>[k,a.length])));
}
