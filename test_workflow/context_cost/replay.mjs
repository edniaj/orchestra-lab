// Offline iteration 1. Run with node test_workflow/context_cost/replay.mjs.
// Pinned pstack 200f8312, ../../vendor/pstack/docs/guide/01-setup.md#L45-L52
// discusses worker budgets. Measuring catalog traffic is an Orchestra experiment.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';

const protocolHash = '8b16d83f76879457b67167062b98836ec95edf0591076f42a3e0cee9adede100';
// Measured skillCall('list_skills', {}) at ../full_stack/snapshot/orchestra/skills.mjs.txt
// (SHA-256 22db62ad7686). Independent of future versions of the catalog.
// The trace retains response length but omits query and folder arguments.
const catalogChars = 10651;
const count = n => Number.isSafeInteger(n) && n >= 0;
const usage = () => ({calls:0, input:0, cached:0, uncached:0, output:0});
function addUsage(t, e) {
  t.calls++;
  t.input += e.input;
  t.cached += e.cached;
  t.uncached += e.input - e.cached;
  t.output += e.output;
}

function describe(lookups) {
  const emitting = usage();
  const following = {calls:0, uncached:0, alsoEmittingCalls:0, alsoEmittingUncached:0};
  let chars = 0;
  for (const row of lookups) {
    chars += row.chars;
    addUsage(emitting, row.call);
    assert.ok(row.next, 'Missing next usage after list_skills');
    following.calls++;
    following.uncached += row.next.uncached;
    if (row.next.lookup) {
      following.alsoEmittingCalls++;
      following.alsoEmittingUncached += row.next.uncached;
    }
  }
  following.outsideEmittingUncached = following.uncached - following.alsoEmittingUncached;
  return {lookups:lookups.length, chars, emitting, following};
}

function summarize(lookups) {
  const byRole = new Map();
  for (const {role} of lookups) byRole.set(role,(byRole.get(role) ?? 0)+1);
  return {
    byRole:Object.fromEntries(byRole),
    all:describe(lookups),
    catalogSized:describe(lookups.filter(r => r.chars === catalogChars)),
    empty:describe(lookups.filter(r => r.chars === 0)),
    other:describe(lookups.filter(r => r.chars > 0 && r.chars !== catalogChars)),
  };
}

function overlap(paths, workers) {
  const repeated = [];
  for (const [path, readers] of paths) {
    if (readers.size < 2) continue;
    const roles = [...readers.keys()].map(id => workers.get(id).role);
    repeated.push({path, reads:[...readers.values()].reduce((a,b) => a+b),
      roles:[...new Set(roles)], readsByWorker:Object.fromEntries(readers)});
  }
  const matching = fn => repeated.filter(p => fn(p.roles)).length;
  return {
    distinct:paths.size, multiWorker:repeated.length,
    crossRole:matching(r => r.length > 1),
    crossRoleExcludingVerify:matching(r => r.filter(role => role !== 'verify').length > 1),
    researchAndBuild:matching(r => r.includes('build') && (r.includes('research') || r.includes('researcher'))),
    repeated,
  };
}

export function replay(events) {
  const workers = new Map(), paths = new Map(), lookups = [];
  const team = usage();
  for (const [i,e] of events.entries()) {
    const id = e.workerId ?? e.worker;
    if (e.role) {
      assert.ok(id && !workers.has(id), 'Missing or duplicate worker');
      workers.set(id, {role:e.role.split('-')[0], pending:[], total:usage()});
    }
    if (!e.tool && e.kind !== 'usage') continue;
    const w = workers.get(id);
    assert.ok(w, 'Unknown worker at line '+(i+1));
    if (e.tool) {
      assert.notEqual(e.tool, 'read_skill', 'Unexpected skill read in iteration 1');
      w.pending.push(e);
      if (e.tool === 'read_file' && !e.failed) {
        assert.ok(e.path, 'Missing read path');
        if (!paths.has(e.path)) paths.set(e.path, new Map());
        const readers = paths.get(e.path);
        readers.set(id, (readers.get(id) ?? 0)+1);
      }
      continue;
    }

    assert.ok([e.input,e.cached,e.output].every(count) && e.input >= e.cached, 'Invalid usage');
    if (!e.input && !e.output) continue;
    addUsage(w.total,e);
    addUsage(team,e);
    // Per-call deltas sum to the worker counters. Reject truncated or duplicated telemetry.
    assert.deepEqual([w.total.input,w.total.cached,w.total.output],
      [e.cumulative_input_tokens,e.cumulative_cached_input_tokens,e.cumulative_output_tokens],
      'Meter mismatch at line '+(i+1));
    const tool = w.pending.find(t => t.tool === 'list_skills');
    if (w.previous) {
      w.previous.next = {line:i+1, uncached:e.input-e.cached, lookup:Boolean(tool)};
      w.previous = undefined;
    }
    if (tool) {
      assert.ok(w.pending.length === 1 && !tool.failed && count(tool.chars), 'Ambiguous list_skills');
      const call = {input:e.input, cached:e.cached, uncached:e.input-e.cached, output:e.output};
      w.previous = {worker:id, role:w.role, line:i+1, chars:tool.chars, call};
      lookups.push(w.previous);
    }
    w.pending = [];
  }
  assert.ok(workers.size && [...workers.values()].every(w => w.total.calls && !w.pending.length),
    'Missing usage for worker or pending tool');
  return {team, ...summarize(lookups), lookups, paths:overlap(paths,workers)};
}

export function replayStudy() {
  const read = path => readFileSync(new URL('../full_stack/results/'+path,import.meta.url),'utf8');
  const protocol = read('protocol.json');
  assert.equal(createHash('sha256').update(protocol).digest('hex'),protocolHash,'Wrong study protocol');
  const missions = JSON.parse(protocol).packages.map(({id, revision}) => {
    const base = id+'-orchestra/';
    const result = JSON.parse(read(base+'result.json'));
    assert.deepEqual([result.id,result.arm,result.revision],[id,'orchestra',revision]);
    const {brief} = JSON.parse(read(base+'state.json'));
    assert.ok(!brief.skills && !/^\s*\//.test(brief.request), 'Unexpected skill selection');
    const raw = read(base+'events.jsonl');
    const eventsHash = createHash('sha256').update(raw).digest('hex');
    const events = raw.trimEnd().split(/\r?\n/).map(JSON.parse);
    assert.deepEqual(events.filter(e => e.role).map(e => e.workerId).sort(),
      events.filter(e => e.completed).map(e => e.workerId).sort(), 'Incomplete worker trace');
    return {id, eventsHash, ...replay(events)};
  });
  return {
    protocolHash,
    interpretation:[
      'Whole observed calls only. No savings or causal effect has been measured.',
      'No skills were selected and no read_skill calls occurred. Each list_skills request had its own emitting call.',
      'Catalog-sized means '+catalogChars+' response characters. Query text is unavailable.',
      'Following is the next call by the same worker. Its uncached input includes other context.',
      'Consecutive lookups overlap. Only outsideEmittingUncached excludes all emitting calls.',
      'Paths count successful reads across workers. Roles group build and fix assignments separately. File contents or revisions can differ.',
    ],
    totals:summarize(missions.flatMap(m => m.lookups)),
    missions,
  };
}

if (import.meta.main) console.log(JSON.stringify(replayStudy(),null,2));
