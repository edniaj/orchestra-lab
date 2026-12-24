import {readFileSync} from 'node:fs';
import test from 'node:test';
import assert from 'node:assert/strict';
import {parse} from './parse.mjs';
import {checkPolicy} from '../check-policy.mjs';

test('all five one-shot Notes patches select a policy that passes the 11 server checks',async ()=>{
  const {runs}=JSON.parse(readFileSync(new URL('results.json',import.meta.url)));
  const events=runs.find(r=>r.events[0].job==='notes').events;
  const answers=events.filter(x=>x.expression);
  assert.equal(answers.length,5);
  const policies=new Set(answers.map(x=>{
    const decide=parse(x.expression,['exists','valid','seen','snapshot']);
    return [0,1,2,3].map(n=>{
      const result=decide({exists:false,valid:false,seen:!!(n&2),snapshot:!!(n&1)});
      assert(['CREATE','HOLD'].includes(result));
      return result==='CREATE'?'1':'0';
    }).join('');
  }));
  for(const policy of policies){
    const grade=await checkPolicy(policy);
    assert.equal(grade.passed,11);
  }
});
