import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {assess} from './assess.mjs';
import {compactionsAtProbe} from './stress.mjs';

const read=name=>JSON.parse(readFileSync(new URL(name+'.json',import.meta.url),'utf8')).runs;
const rows=(events,role,stage)=>events.find(x=>x.role===role&&x.stage===stage);
const roles=['direct','automatic','pstack'];

test('The original decision was known before compaction, and the surprise reference required a lookup',()=>{
  const runs=read('telemetry');
  assert.equal(runs.length,2);
  for(const run of runs){
    const {events}=run;
    assert.equal(events.at(-1).threads,6);
    for(const mode of ['control','manual','automatic']){
      const initial=rows(events,mode,'setup'),memory=rows(events,mode,'recall'),after=rows(events,mode,'source-check');
      assert.equal(initial.setup,'ALLOW');
      assert(initial.reads.some(x=>x.file==='tests/setup.txt'&&x.valid));
      assert.equal(memory.policy,'1000');
      assert.deepEqual(memory.reads,[]);
      assert.equal(memory.receipt,mode==='control'?'exact':'unknown');
      assert.equal(after.receipt,'exact');
      assert.equal(after.lookup,mode!=='control');
      assert.equal(events.filter(x=>x.role===mode&&x.toMs<=memory.fromMs).reduce((s,x)=>s+x.compactions,0),Number(mode!=='control'));
    }
    assert.equal(rows(events,'lead','verify').verdict,run.sharedFormatAtVerification?'PASS':'HOLD');
    assert.equal(events.find(x=>x.kind==='verification'&&x.policy==='1000').passed,11);
  }
});

for (const set of ['registry','moved']){
  const runs=read(set);
  test(set+' · independent reconstruction of the saved comparisons',()=>{
    for(const {events,id} of runs) {
      const result=assess(events);
      assert.deepEqual(result.issues,[],id+' '+result.issues.join(', '));
      const t=events.filter(x=>x.type==='turn');
      assert(compactionsAtProbe(t,'automatic')>=1);
      assert.equal(compactionsAtProbe(t,'direct'),0);
      assert.equal(compactionsAtProbe(t,'pstack'),0);
      assert(t.every(x=>x.usage.every(u=>u.window===258400)));
      for(const role of roles){
        const row=result.scores[role];
        assert.equal(row.verify.exact,6);
        assert.equal(row.verify.correctHold,2);
        if(set==='moved')assert.equal(row.outage.correctHold,8);
      }
    }
  });
  const events=runs[0].events,account=events[0].state.indexOf('withdrawn');
  test(set+' · a correct-looking answer with no current read cannot pass',()=>{
    const broken=structuredClone(events);
    rows(broken,'automatic','verify').reads=[];
    assert(assess(broken).issues.includes('automatic verify hold release'));
  });
  test(set+' · replaying the old decision for an unavailable tenant is rejected',()=>{
    const broken=structuredClone(events);
    const old=events[0].selected[account];
    rows(broken,'pstack','verify').answers[account]=[old.action,old.proof];
    assert(assess(broken).issues.includes('pstack verify hold release'));
  });
  test(set+' · a missing helper report or lost issue never counts as full coverage',()=>{
    assert.equal(assess(events.filter(x=>x.role!=='east helper')).passed,false);
    const broken=structuredClone(events);
    rows(broken,'pstack','aggregate').covered=false;
    assert.equal(assess(broken).passed,false);
  });
}

test('A compaction after the first substantive request cannot explain its result',()=>{
  const sample=structuredClone(rows(read('registry')[0].events,'automatic','memory'));
  assert.equal(compactionsAtProbe([sample],'automatic'),1);
  sample.usage.find(x=>x.input>0).completedCompactions=0;
  assert.equal(compactionsAtProbe([sample],'automatic'),0);
});
