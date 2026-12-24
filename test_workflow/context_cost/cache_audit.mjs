// Offline only. Run node test_workflow/context_cost/cache_audit.mjs to regenerate the CSV.
// The transport already suppresses repeated updates. We can check only retained events.
// Paths count successful read_file calls. Ranges and revisions may differ. The log cannot
// identify duplicated content, physical storage or the origin of cached input.
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync, writeFileSync} from 'node:fs';

const read = file => readFileSync(new URL('../full_stack/results/'+file, import.meta.url), 'utf8');
const count = n => Number.isSafeInteger(n) && n >= 0;
const sum = (rows,key) => rows.reduce((n,r) => n+r[key], 0);
const counters = {input:'input_tokens', cached:'cached_input_tokens', output:'output_tokens'};
const mainRoles = new Set(['lead','research','plan','verify']);

export function auditEvents(events, model, sessions = new Set()) {
  const workers = new Map(), paths = new Map(), seen = new Set();
  let reads = 0, first_input = 0, first_cached = 0, first_calls_with_cache = 0, calls_with_cache = 0;
  for (const [index,e] of events.entries()) {
    const id = e.workerId ?? e.worker, at = id+' line '+(index+1);
    const key = JSON.stringify(e, Object.keys(e).sort());
    assert.ok(!seen.has(key), 'Duplicate event '+at);
    seen.add(key);
    if (e.packRevision) continue; // Skill selection precedes worker startup.
    if (e.role) {
      assert.ok(id && !workers.has(id), 'Invalid worker '+at);
      workers.set(id, {role:e.role, input:0, cached:0, output:0, calls:0, peak_input:0});
      continue;
    }
    const w = workers.get(id);
    assert.ok(w && !w.done, 'Unknown or completed worker '+at);
    if (e.kind === 'isolation') {
      const hash = e.session_id_hash;
      assert.match(hash, /^[a-f0-9]{64}$/);
      assert.ok(!w.isolated && hash === e.thread_id_hash && !sessions.has(hash), 'Session reuse or mismatch '+at);
      assert.deepEqual([e.ephemeral,e.parentless,e.isolated_dynamic_tools,e.inherited_instruction_count,
        e.environment_count,e.sandbox,e.network_access,e.approval_policy,e.model,e.model_provider,e.reasoning_effort],
        [true,true,true,0,0,'readOnly',false,'never',model,'openai','medium'], 'Isolation '+at);
      sessions.add(hash);
      w.isolated = true;
      continue;
    }
    assert.ok(w.isolated, 'Missing isolation '+at);
    if (e.completed === true) {
      assert.ok(w.calls && !w.pending, 'Missing usage '+at);
      w.done = true;
      continue;
    }
    if (e.tool) {
      w.pending = true;
      if (e.tool === 'read_file' && !e.failed) {
        assert.ok(typeof e.path === 'string' && e.path, 'Missing path '+at);
        if (!paths.has(e.path)) paths.set(e.path, new Set());
        paths.get(e.path).add(id);
        reads++;
      }
      continue;
    }
    assert.equal(e.kind,'usage','Unexpected event '+at);
    assert.deepEqual([e.model,e.window,e.window_tokens],[model,258400,258400], 'Model or window '+at);
    assert.ok(e.input > 0 && e.cached <= e.input, 'Invalid input or cached subset '+at);
    for (const [field,token] of Object.entries(counters)) {
      const cumulative = e['cumulative_'+token];
      assert.ok(count(e[field]) && count(cumulative), 'Invalid '+field+' counter '+at);
      assert.equal(e[token],e[field], 'Inconsistent '+field+' alias '+at);
      assert.equal(cumulative-w[field],e[field], 'Inconsistent '+field+' delta '+at);
      w[field] = cumulative;
    }
    if (!w.calls) {
      first_input += e.input;
      first_cached += e.cached;
      if (e.cached) first_calls_with_cache++;
    }
    if (e.cached) calls_with_cache++;
    w.calls++;
    w.peak_input = Math.max(w.peak_input,e.input);
    w.pending = false;
  }
  const rows = [...workers.values()];
  assert.ok(rows.length && rows.every(w => w.done), 'Incomplete trace');
  const team_input = sum(rows,'input'), cached_input = sum(rows,'cached'), team_output = sum(rows,'output');
  const lead_input = sum(rows.filter(w => mainRoles.has(w.role)),'input');
  // Each worker's first visit contributes one worker/path pair, even on a shared path.
  const readers = [...paths.values()], worker_paths = sum(readers,'size');
  const totals = {workers:rows.length, calls:sum(rows,'calls'), calls_with_cache,
    first_input, first_cached, first_calls_with_cache, lead_input, helper_input:team_input-lead_input,
    team_input, cached_input, uncached_input:team_input-cached_input, team_output, team_tokens:team_input+team_output,
    reads, distinct_paths:paths.size, multi_worker_paths:readers.filter(s => s.size > 1).length,
    worker_paths, same_worker_revisits:reads-worker_paths, other_worker_appearances:worker_paths-paths.size};
  return {workers,totals};
}

// These five archived tables have no embedded commas or multiline cells.
function records(file) {
  const [head,...lines] = read(file+'.csv').trimEnd().split(/\r?\n/);
  const keys = head.split(',');
  const rows = lines.map(line => {
    const cells = line.split(',').map(s => s.replace(/^"(.*)"$/,'$1'));
    assert.equal(cells.length, keys.length, file+' columns');
    return Object.fromEntries(keys.map((k,i) => [k,cells[i]]));
  });
  return (where,expected) => {
    const found = rows.filter(r => Object.keys(where).every(k => r[k] === where[k]));
    const label = file+' '+JSON.stringify(where);
    assert.equal(found.length,1,label);
    for (const [k,v] of Object.entries(expected)) assert.equal(found[0][k],String(v),label+' '+k);
  };
}

export function auditStudy() {
  const protocol = read('protocol.json');
  assert.equal(createHash('sha256').update(protocol).digest('hex'),
    '8b16d83f76879457b67167062b98836ec95edf0591076f42a3e0cee9adede100','Original protocol');
  const [window,opening,overlap,score,summary] =
    ['windows','call_usage','read_overlap','scorecard','by_arm'].map(records);
  const sessions = new Set(), rows = [], overall = [];
  const usage = ({lead_input,helper_input,team_input,cached_input,uncached_input,team_output,team_tokens}) =>
    ({lead_input,helper_input,team_input,cached_input,uncached_input,team_output,team_tokens});
  for (const arm of ['codex','orchestra']) {
    const group = [];
    for (const {id,model,revision} of JSON.parse(protocol).packages) {
      const slot = id+'-'+arm;
      const events = read(slot+'/events.jsonl').trimEnd().split(/\r?\n/).map(JSON.parse);
      assert.equal(events[0].revision,revision,slot);
      const {workers,totals:t} = auditEvents(events,model,sessions);
      for (const [worker,{role,input,cached,output,peak_input}] of workers) {
        window({slot,worker},{role,model,input,cached,output,peak_input,window:258400,compactions:0});
      }
      opening({slot,activity:'opening'},{following_calls:t.workers,following_input:t.first_input,following_cached:t.first_cached});
      overlap({slot},{workers:t.workers,distinct_paths:t.distinct_paths,multi_worker_paths:t.multi_worker_paths});
      score({slot},{...usage(t),model,compactions:0});
      rows.push({arm,mission:id,...t});
      group.push(t);
    }
    // Sum mission-level counts. The same path in two missions counts twice.
    const totals = Object.fromEntries(Object.keys(group[0]).map(k => [k,sum(group,k)]));
    summary({arm},{...usage(totals),matched:6,usage_complete:true});
    overall.push({arm,mission:'ALL',...totals});
  }
  return [...rows,...overall];
}

if (import.meta.main) {
  const rows = auditStudy();
  const csv = [Object.keys(rows[0]),...rows.map(Object.values)].map(r => r.join(',')).join('\n')+'\n';
  writeFileSync(new URL('cache_audit.csv',import.meta.url),csv);
  console.log(rows.filter(r => r.mission === 'ALL'));
}
