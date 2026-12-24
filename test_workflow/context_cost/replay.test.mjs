import assert from 'node:assert/strict';
import test from 'node:test';
import {replay, replayStudy} from './replay.mjs';

const start = (workerId,role) => ({workerId,role});
const list = (workerId,chars) => ({workerId,tool:'list_skills',chars});
const read = (workerId,failed=false) => ({workerId,tool:'read_file',path:'foo.py',failed});
function meter(worker) {
  let total = 0, hits = 0, generated = 0;
  return (input,cached,output) => ({
    kind:'usage', worker, input, cached, output,
    cumulative_input_tokens:total+=input,
    cumulative_cached_input_tokens:hits+=cached,
    cumulative_output_tokens:generated+=output,
  });
}

test('keep interleaved workers separate and identify the overlap of consecutive lookups', () => {
  const a = meter('a'), b = meter('b');
  const r = replay([
    start('a','build-one'), start('b','build-two'),
    list('a',0), b(100,0,30), a(12,0,1),
    list('a',10651), a(0,0,0), a(16,12,2), b(220,96,25),
    a(80,16,4),
  ]);
  assert.deepEqual(r.all.emitting, {calls:2,input:28,cached:12,uncached:16,output:3});
  assert.deepEqual(r.all.following, {calls:2,uncached:68,alsoEmittingCalls:1,
    alsoEmittingUncached:4,outsideEmittingUncached:64});
  assert.equal(r.empty.lookups,1);
  assert.equal(r.catalogSized.chars,10651);
  assert.equal(r.catalogSized.following.uncached,64);
  assert.equal(r.all.emitting.uncached+r.all.following.outsideEmittingUncached,80);
});

test('count successful reads per worker while grouping builders and retaining verification', () => {
  const a = meter('a'), b = meter('b'), c = meter('c'), d = meter('d');
  const r = replay([
    start('a','build-a'), start('b','build-b'), start('c','verify'), start('d','researcher'),
    read('a'),a(3,0,1), read('b'),b(3,0,1), read('a'),a(5,3,1),
    read('c'),c(3,0,1), read('d',true),d(3,0,1),
  ]);
  assert.deepEqual(r.paths, {distinct:1,multiWorker:1,crossRole:1,crossRoleExcludingVerify:0,
    researchAndBuild:0,repeated:[{path:'foo.py',reads:4,roles:['build','verify'],readsByWorker:{a:2,b:1,c:1}}]});
});

test('refuse ambiguous, duplicated or incomplete metering', () => {
  const opening = [start('a','plan'),list('a',0)], first = meter('a')(4,1,2);
  assert.throws(() => replay(opening),/Missing usage/);
  assert.throws(() => replay([...opening,read('a'),first]),/Ambiguous/);
  assert.throws(() => replay([...opening,first,first]),/Meter mismatch/);
  assert.throws(() => replay([...opening,first]),/Missing next usage/);
  assert.throws(() => replay([...opening,{...first,cached:5}]),/Invalid usage/);
});

test('reconcile all six frozen Orchestra traces against the original observations', () => {
  const {totals,missions} = replayStudy();
  assert.deepEqual(missions.map(m => [m.id,m.all.lookups,m.catalogSized.lookups,m.paths.researchAndBuild]),[
    ['F01',8,2,22],['F02',7,2,25],['F03',9,3,27],
    ['F04',12,3,24],['F05',15,5,22],['F06',9,2,19],
  ]);
  assert.equal(totals.all.chars,185881);
  assert.deepEqual(totals.byRole,{build:56,fix:4});
  assert.deepEqual(missions.map(m => m.paths.crossRole),[26,28,32,28,25,24]);
  assert.equal(totals.empty.lookups,36);
  assert.deepEqual(totals.all.emitting,{calls:60,input:334195,cached:310316,uncached:23879,output:1368});
  assert.equal(totals.all.following.uncached,46673);
  assert.equal(totals.all.following.outsideEmittingUncached,40522);
  assert.equal(totals.catalogSized.following.uncached,43511);
  assert.equal(totals.catalogSized.following.outsideEmittingUncached,38389);
});
