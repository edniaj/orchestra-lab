import test from 'node:test';
import assert from 'node:assert/strict';
import * as contract from './contract.mjs';
import {agents} from './agents.mjs';

const profile = {version:1,roles:{frame:'ultra',research:'high',plan:'high','arena-*':'high',
  researcher:'medium','build-*':'medium','fix-*':'medium',verify:'medium',mapper:'medium'}};
const current = {version:2,roles:{...profile.roles,'build-*':'high'}};
const saved = effort=>JSON.parse(JSON.stringify({request:'test',confirmed:true,repo:'.',cases:['ok'],
  checks:[['node','--version']],retries:0,model:'gpt-6.3-astra',effort}));

test('new role-based runs raise only the builder to High',()=>{
  assert.deepEqual(contract.ROLE_EFFORTS,current);
});

for (const policy of [profile,current]) test('saved profile v'+policy.version+' controls dispatch and telemetry',async()=>{
  const brief = saved(policy);
  contract.validateBrief(brief);
  for (const [role,expected] of Object.entries(policy.roles))
    assert.equal(contract.resolveEffort(brief,role.replace('*','Main_2-A')),expected);
  assert.equal(contract.resolveEffort(brief,'arena-1'),'high');
  const dispatched = [], recorded = [], base = new Map();
  const team = agents({brief,base,signal:new AbortController().signal,
    trace:row=>{if (row.role) recorded.push([row.role,row.effort]);},
    client:{run:async job=>{
      dispatched.push([job.workerId.replace(/-\d+$/,''),job.effort]);
      return '{"status":"blocked","summary":"Offline dispatch test"}';
    }}});
  const task = {id:'reader',writes:['reader.js']}, plan = {tasks:[task]};
  await team.build(base,plan,task,assert.fail);
  await team.build(base,plan,task,assert.fail,'Repair the input');
  await team.verify(base,plan,[],'',assert.fail);
  assert.deepEqual(dispatched,[['build-reader',policy.roles['build-*']],['fix-reader','medium'],['verify','medium']]);
  assert.deepEqual(recorded,dispatched);
});

test('split rejects unknown, malformed and inherited names',()=>{
  for (const role of [null,['frame'],'','other','research-1','arena-','arena- a','build-','build-1a',
    'fix-_a','fix-a/b','BUILD-A','build-*','toString','constructor','__proto__'])
    assert.throws(()=>contract.resolveEffort(saved(profile),role),/role/i);
});

test('only the two exact saved Astra profiles are valid',()=>{
  for (const effort of [undefined,null,'adaptive','roles','ultra','unknown',{},[],{...profile,version:2},
    {...current,version:1},{...current,version:3},{...current,roles:{...current.roles,'fix-*':'high'}},
    {...profile,extra:true},{version:1,roles:{}},{version:1,roles:{...profile.roles,plan:'medium'}},
    {version:1,roles:{...profile.roles,other:'high'}}])
    assert.throws(()=>contract.validateBrief(saved(effort),true),/effort/i);
  assert.throws(()=>contract.validateBrief({...saved(profile),model:'other'}),/effort/i);
  assert.throws(()=>contract.validateBrief({...saved(current),model:'other'}),/effort/i);
});

test('explicit scalar effort stays fixed on Astra and other models',()=>{
  for (const effort of ['low','medium','high','xhigh']) {
    for (const model of ['gpt-6.3-astra','other']) {
      const brief = {...saved(effort),model};
      contract.validateBrief(brief);
      for (const role of ['frame','research','build-A','fix-A','verify']) assert.equal(contract.resolveEffort(brief,role),effort);
    }
  }
});
