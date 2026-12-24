import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
import {auditEvents,auditStudy} from './cache_audit.mjs';

const model = 'fixture';
function session(worker = 'a') {
  const hash = worker.repeat(64);
  const start = {workerId:worker,role:'lead'};
  const isolation = {kind:'isolation',worker,thread_id_hash:hash,session_id_hash:hash,model,
    ephemeral:true,parentless:true,isolated_dynamic_tools:true,inherited_instruction_count:0,
    environment_count:0,sandbox:'readOnly',network_access:false,approval_policy:'never',
    reasoning_effort:'medium',model_provider:'openai'};
  const call = n => ({kind:'usage',worker,model,window:258400,window_tokens:258400,
    input:10,input_tokens:10,cumulative_input_tokens:10*n,
    cached:3,cached_input_tokens:3,cumulative_cached_input_tokens:3*n,
    output:2,output_tokens:2,cumulative_output_tokens:2*n});
  return [start,isolation,call(1),call(2),{workerId:worker,completed:true}];
}

test('equal request sizes count when totals advance, including a nonzero opening cache', () => {
  const a = session(), b = session('b');
  const read = (workerId,ms) => ({workerId,ms,tool:'read_file',path:'x'});
  const {totals:t} = auditEvents([a[0],a[1],b[0],b[1],read('a',1),a[2],read('b',2),b[2],
    read('a',3),a[3],{...read('b',4),failed:true},b[3],a[4],b[4]],model);
  assert.deepEqual([t.calls,t.first_input,t.first_cached,t.first_calls_with_cache],[4,20,6,2]);
  assert.deepEqual([t.team_input,t.cached_input,t.uncached_input,t.team_output,t.team_tokens],[40,12,28,8,48]);
  assert.deepEqual([t.reads,t.distinct_paths,t.multi_worker_paths,t.worker_paths,
    t.same_worker_revisits,t.other_worker_appearances],[3,1,1,2,1,1]);
});

test('rejects missing, nonintegral, inconsistent and impossible usage', () => {
  for (const change of [{input:undefined},{output:-1},{cached:1.5},{window_tokens:null},
    {cached_input_tokens:0},{cumulative_input_tokens:null},{cumulative_output_tokens:1},
    {cumulative_cached_input_tokens:2},{cached:11,cached_input_tokens:11,cumulative_cached_input_tokens:11}]) {
    const events = session();
    Object.assign(events[2],change);
    assert.throws(() => auditEvents(events,model),assert.AssertionError);
  }
});

test('rejects duplicates, missing updates and meter warnings', () => {
  const [start,iso,one,two,end] = session();
  for (const invalid of [[one,one],[one,{...one,ms:5}],[two],[],[one,{worker:'a',kind:'meter-issue'}]]) {
    assert.throws(() => auditEvents([start,iso,...invalid,end],model),assert.AssertionError);
  }
});

test('requires one isolated session per worker, unique across missions', () => {
  const sessions = new Set();
  auditEvents(session(),model,sessions);
  assert.throws(() => auditEvents(session(),model,sessions),/reuse/);
  const [start,iso,...rest] = session();
  for (const invalid of [[],[iso,{...iso,ms:9}],[{...iso,parentless:false}],[{...iso,thread_id_hash:'b'.repeat(64)}]]) {
    assert.throws(() => auditEvents([start,...invalid,...rest],model),assert.AssertionError);
  }
  assert.throws(() => auditEvents(session().slice(0,-1),model),/Incomplete/);
});

test('six matched missions, original exports and checked-in CSV agree', () => {
  const rows = auditStudy();
  assert.equal(rows.length,14);
  const totals = rows.filter(r => r.mission === 'ALL');
  assert.deepEqual(totals.map(t => [t.arm,t.workers,t.calls,t.first_input,t.first_cached,t.reads]),
    [['codex',6,633,5238,0,233],['orchestra',71,1913,139072,0,961]]);
  const csv = readFileSync(new URL('cache_audit.csv',import.meta.url),'utf8').trimEnd().split(/\r?\n/);
  assert.deepEqual(csv,[Object.keys(rows[0]),...rows.map(Object.values)].map(r => r.join(',')));
});
