// Compare only matched attempts. All changes are relative to the direct Codex arm.
import assert from 'node:assert/strict';

export const labels={codex:'Direct Codex',ours:'Our V1',ryan:'Ryan',pstack:'pstack',dex:'Dex'};
const roles=Object.keys(labels);
const sum=(rs,k)=>rs.reduce((n,r)=>n+r[k],0);
const median=values=>{
  const a=[...values].sort((a,b)=>a-b);
  return (a[Math.floor((a.length-1)/2)]+a[Math.floor(a.length/2)])/2;
};
const pct=(value,base)=>base===0?null:100*(value-base)/base;

export function compare(rows){
  assert(rows.length,'No results');
  const [first]=rows;
  const blocks=new Map();
  for(const r of rows){
    for(const field of ['study','condition','window','model']){
      assert(r[field]&&r[field]===first[field],'Mismatched '+field);
    }
    assert(roles.includes(r.role),'Unknown method '+r.role);
    assert(r.id,'Missing attempt ID');
    const block=blocks.get(r.id)??new Map();
    assert(!block.has(r.role),'Duplicate method in '+r.id);
    for(const field of ['score','possible','window','leadPeak','leadInput','teamInput','leadCompactions','compactions']){
      assert(Number.isSafeInteger(r[field])&&r[field]>=0,'Invalid '+field);
    }
    assert(r.possible>0&&r.score<=r.possible,'Impossible score');
    assert(r.leadPeak>0&&r.leadPeak<=r.leadInput&&r.leadInput<=r.teamInput,'Invalid main or team input');
    assert(r.leadCompactions<=r.compactions,'Invalid compaction count');
    block.set(r.role,r);
    blocks.set(r.id,block);
  }
  for(const [id,block] of blocks){
    for(const role of roles)assert(block.has(role),'Missing '+role+' in '+id);
    for(const r of block.values()){
      assert.equal(r.possible,block.get('codex').possible,'Mismatched score scale');
      assert.equal(r.task,block.get('codex').task,'Mismatched task');
    }
  }
  const results=roles.map(role=>{
    const rs=rows.filter(r=>r.role===role);
    const total=key=>sum(rs,key);
    const lower=key=>rs.filter(r=>r[key]<blocks.get(r.id).get('codex')[key]).length;
    return {study:first.study,condition:first.condition,model:first.model,window:first.window,
      role,attempts:rs.length,score:total('score'),possible:total('possible'),
      windowUsed:median(rs.map(r=>r.leadPeak)),main:total('leadInput'),
      helpers:total('teamInput')-total('leadInput'),total:total('teamInput'),
      mainCompactions:total('leadCompactions'),teamCompactions:total('compactions'),
      smallerWindowCases:lower('leadPeak'),lowerMainCases:lower('leadInput'),lowerTotalCases:lower('teamInput')};
  });
  const [base]=results;
  return results.map(r=>({...r,scoreDelta:r.score-base.score,
    windowUsedPctChange:pct(r.windowUsed,base.windowUsed),mainPctChange:pct(r.main,base.main),
    helperDelta:r.helpers-base.helpers,totalDelta:r.total-base.total,totalPctChange:pct(r.total,base.total),
    mainCompactionsDelta:r.mainCompactions-base.mainCompactions,teamCompactionsDelta:r.teamCompactions-base.teamCompactions}));
}

export function groupComparisons(rows){
  const group=Map.groupBy(rows,r=>JSON.stringify([r.study,r.condition]));
  return [...group.values()].flatMap(compare);
}

const format=n=>n.toLocaleString('en-US');
const change=p=>p===null?'—':(p>0?'+':'')+p.toFixed(1)+'%';
export function table(summary){
  const data=['| Method | Score | Window used | Main input | Helpers | Total input | Compactions |',
    '| --- | ---: | ---: | ---: | ---: | ---: | ---: |'];
  for(const r of summary){
    const withDelta=(n,p)=>format(n)+(r.role==='codex'?'':' ('+change(p)+')');
    data.push('| '+[labels[r.role],r.score+'/'+r.possible,withDelta(r.windowUsed,r.windowUsedPctChange),
      withDelta(r.main,r.mainPctChange),format(r.helpers),withDelta(r.total,r.totalPctChange),
      r.mainCompactions+' / '+r.teamCompactions].join(' | ')+' |');
  }
  return data.join('\n');
}
