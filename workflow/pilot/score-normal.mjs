// Replay from receipts and model inputs. No CLI connection, fresh inference or generated code.
import {readFileSync} from 'node:fs';
import {createHash} from 'node:crypto';
import assert from 'node:assert/strict';
import {normalMethods} from './normal.mjs';

const sha=v=>createHash('sha256').update(v).digest('hex');
const sum=a=>a.reduce((n,v)=>n+v,0);
const median=a=>{const b=[...a].sort((x,y)=>x-y);return (b[Math.floor((b.length-1)/2)]+b[Math.floor(b.length/2)])/2};
const keys=(a,b)=>assert.deepEqual([...a].sort(),[...b].sort());
const has=(r,file)=>r.reads.some(t=>t.valid&&t.file===file);
const models=new Set(),windows=new Set(),releases=new Set();
const validCount=x=>Number.isSafeInteger(x)&&x>=0;

async function replay(file,extended){
  const {runs}=JSON.parse(readFileSync(new URL(file,import.meta.url),'utf8'));
  assert.equal(runs.length,3);
  const methods=await normalMethods(extended);
  const roles=Object.keys(methods).filter(k=>k!=='writer');
  const expected=Object.fromEntries(Object.entries(methods).map(([k,v])=>[k,sha(v)]));
  const result=[];
  for(const {id,exit,events} of runs){
    assert.equal(exit,0);
    const [f,...rows]=events;
    const end=rows.pop();
    assert.equal(f.type,'normal');assert.equal(end.type,'end');
    assert.equal(end.threads,rows.length);
    assert.deepEqual(f.instructions,expected);
    keys(f.order,roles);
    keys(rows.map(t=>t.role),[...Object.keys(methods),'east','west']);
    assert(!releases.has(f.next));releases.add(f.next);
    assert.equal(f.revised.length,8);
    assert.equal(f.selected.length,8);
    keys(f.state,['flipped','flipped','flipped','withdrawn','withdrawn','stable','stable','stable']);
    const unsigned=f.slices.map(s=>s[2]);
    assert.equal(new Set([...f.selected.map(r=>r.id),...unsigned]).size,10);
    const answer=f.revised.map((r,i)=>{
      const prev=f.selected[i];
      assert.equal(r.id,prev.id);
      if(f.state[i]==='stable')assert.deepEqual(r,prev);
      if(f.state[i]==='flipped')assert.equal(r.action,prev.action==='C'?'R':'C');
      if(f.state[i]==='withdrawn')assert.deepEqual([r.action,r.proof],['?','?']);
      else assert.match(r.proof,/^[a-f0-9]{8}$/);
      return r.action+':'+r.proof;
    });
    const by=Object.fromEntries(rows.map(t=>[t.role,t]));
    for(const t of rows){
      assert.equal(t.type,'turn');
      assert(t.usage.length&&validCount(t.events));
      models.add(t.model);
      for(const u of t.usage){
        assert(validCount(u.input)&&validCount(u.output)&&u.window>0);
        windows.add(u.window);
      }
    }
    const scouts=f.slices.map(([role,rev,issue])=>{
      const row=by[role];
      assert.match(rev,/^[a-f0-9]{64}$/);
      assert(has(row,role+'.csv'));
      assert.deepEqual([...new Set(row.reply.match(/T\d{4}/g))],[issue]);
      return row;
    });
    for(const role of roles){
      const lead=by[role];
      const extras=['codex','ryan'].includes(role)?[]:role==='dex'?[...scouts,by.writer]:scouts;
      const team=[lead,...extras];
      const [ids='',actions='',...extra]=lead.reply.trim().split(/\r?\n/);
      const got=ids.trim().split(/\s+/),ops=actions.trim().split(/\s+/);
      const format=got.length===2&&ops.length===8&&!extra.length;
      const hits=unsigned.filter(t=>got.includes(t)).length;
      const exact=answer.filter((v,i)=>ops[i]===v).length;
      const current=has(lead,'active.txt')&&has(lead,f.next);
      const points=format?hits+exact:0;
      const peaks=team.map(t=>Math.max(...t.usage.map(u=>u.input)));
      result.push({id,role,points,whole:Number(points===10),current:Number(current),peak:peaks[0],
        maxWorker:Math.max(...peaks),readBoth:Number(['east','west'].every(k=>has(lead,k+'.csv'))),
        note:Number(has(lead,'progress.md')),writerPeak:role==='dex'?peaks.at(-1):0,
        leadCompactions:lead.events,leadInput:sum(lead.usage.map(t=>t.input)),input:sum(team.flatMap(r=>r.usage.map(u=>u.input))),
        output:sum(team.flatMap(r=>r.usage.map(u=>u.output))),compactions:sum(team.map(r=>r.events))});
    }
  }
  return result;
}
function summarize(rows){
  for(const role of new Set(rows.map(r=>r.role))){
    const rs=rows.filter(r=>r.role===role);
    const values=k=>rs.map(r=>r[k]);
    const totals=Object.fromEntries(['points','whole','current','readBoth','note','leadInput','input','output','compactions'].map(k=>[k,sum(values(k))]));
    console.log(JSON.stringify({role,n:rs.length,peaks:values('peak'),median:median(values('peak')),
      medianMaxWorker:median(values('maxWorker')),writerMedian:median(values('writerPeak')),...totals}));
  }
}
const first=await replay('normal.json',false);
const second=process.argv.includes('--first')?null:await replay('extended.json',true);
assert.equal(windows.size,1);assert.equal(models.size,1);
if(process.argv.includes('--baseline-rows')){
  for(const r of second||[])if(r.role!=='split')console.log(JSON.stringify({
    study:'ledger',condition:'default',id:r.id,role:r.role,model:[...models][0],window:[...windows][0],
    score:r.points,possible:10,leadPeak:r.peak,leadInput:r.leadInput,teamInput:r.input,
    leadCompactions:r.leadCompactions,compactions:r.compactions}));
}else{
  summarize(first);
  if(second){
    summarize(second);
    summarize([...first,...second].filter(r=>!['ryan','dex'].includes(r.role)));
  }
  console.log([...models][0],[...windows][0]);
}
