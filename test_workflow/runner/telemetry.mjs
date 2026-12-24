import { appendFileSync, readFileSync, writeFileSync } from 'node:fs'
import { join, posix } from 'node:path'
import { performance } from 'node:perf_hooks'

function cell(value) {
  const text = String(value ?? '')
  return /[",\r\n]/.test(text) ? '"' + text.replaceAll('"', '""') + '"' : text
}

// Read the committed schemas without adding observations to the template files.
function writeTable(dir, name, rows) {
  const header = readFileSync(new URL(`../data/${name}.csv`, import.meta.url), 'utf8')
    .split(/\r?\n/, 1)[0].replace(/^\uFEFF/, '')
  const keys = header.split(',')
  const records = rows.map(row => keys.map(key => cell(row[key])).join(','))
  writeFileSync(join(dir, name + '.csv'), [header, ...records, ''].join('\r\n'),
    { flag: 'wx', flush: true })
  return keys
}

function count(value) {
  return Number.isSafeInteger(value) && value >= 0 ? value : undefined
}

// A missing report must not turn into a zero or a deceptively small total.
function sum(rows, key) {
  if (rows.some(row => row[key] == null)) return undefined
  return rows.reduce((total, row) => total + row[key], 0)
}

function peak(workers) {
  if (workers.some(worker => worker.peak_input_tokens == null)) return undefined
  return workers.reduce((best, worker) =>
    !best || worker.peak_input_tokens > best.peak_input_tokens ? worker : best, undefined)
}

// Count the union of inclusive ranges, without allocating an entry per line.
function covered(ranges) {
  let last = 0
  let size = 0
  for (const { start_line, end_line } of ranges) {
    size += Math.max(0, end_line - Math.max(last, start_line - 1))
    last = Math.max(last, end_line)
  }
  return size
}

function retrieval(calls, workers) {
  const files = new Map()
  const guides = new Set()
  let complete = true
  let repeated = 0
  let overlap = 0
  for (const call of calls) {
    if (call.tool !== 'read_file' || !['ok', 'success', 'completed'].includes(call.status)
        || call.output_chars === 0) continue
    const path = typeof call.path === 'string' && call.path
      ? posix.normalize(call.path.replaceAll('\\', '/')) : ''
    if (/^guides\/[^/]+\.md$/.test(path)) guides.add(path)
    if (!call.source_revision || !path || !count(call.start_line)
        || !count(call.end_line) || call.end_line < call.start_line) {
      complete = false
      continue
    }
    const key = JSON.stringify([call.source_revision, path])
    if (!files.has(key)) files.set(key, [])
    files.get(key).push(call)
    repeated += call.end_line - call.start_line + 1
  }
  for (const ranges of files.values()) {
    ranges.sort((a, b) => a.start_line - b.start_line)
    repeated -= covered(ranges)
    const lead = ranges.filter(r => workers.get(r.worker_id).role === 'lead')
    const scout = ranges.filter(r => workers.get(r.worker_id).role === 'researcher')
    const both = ranges.filter(r => ['lead', 'researcher'].includes(workers.get(r.worker_id).role))
    overlap += covered(lead) + covered(scout) - covered(both)
  }
  return {
    source_calls: calls.length,
    repeat_lines: complete ? repeated : undefined,
    lead_scout_overlap_lines: complete ? overlap : undefined,
    guides_opened: guides.size,
  }
}

function teamMetrics(workers, calls, setup) {
  const team = [...workers.values()]
  if (!team.length) return {}
  const leads = team.filter(w => w.role === 'lead')
  const helpers = team.filter(w => w.role !== 'lead')
  const mainPeak = peak(leads)
  // A single unexpected exposure matters in an original run. In a guided run
  // every worker, including a replacement, must receive the map.
  const maps = team.map(w => w.root_map_loaded)
  const expected = setup === 'guided'
  const mapLoaded = maps.includes(!expected) ? !expected
    : maps.every(value => value === expected) ? expected : undefined
  return {
    worker_ms: team.reduce((total, w) => total + w.end_ms - w.start_ms, 0),
    main_peak_input_tokens: mainPeak?.peak_input_tokens,
    main_window_tokens: mainPeak?.window_tokens,
    helper_peak_input_tokens: peak(helpers)?.peak_input_tokens,
    main_input_tokens: leads.length ? sum(leads, 'input_tokens') : undefined,
    helper_input_tokens: sum(helpers, 'input_tokens'),
    team_input_tokens: sum(team, 'input_tokens'),
    main_output_tokens: leads.length ? sum(leads, 'output_tokens') : undefined,
    helper_output_tokens: sum(helpers, 'output_tokens'),
    team_output_tokens: sum(team, 'output_tokens'),
    cached_input_tokens: sum(team, 'cached_input_tokens'),
    main_compactions: leads.length ? sum(leads, 'completed_compactions') : undefined,
    team_compactions: sum(team, 'completed_compactions'),
    helpers_launched: helpers.length,
    root_map_loaded: mapLoaded,
    ...retrieval(calls, workers),
  }
}

// The caller passes sanitized event metadata and per-request token deltas.
// One instance spans the entire launch, including every replacement lead.
export function createTelemetry({ dir, runId, row, model, trigger, limits, onLimit }) {
  const origin = performance.now()
  const journal = join(dir, 'events.jsonl')
  const workers = new Map()
  const usageEvents = []
  const calls = []
  const spent = { input: 0, output: 0 }
  let limitHit = false
  let serial = 0
  let activeHelpers = 0
  let maxHelpers = 0
  let handoffs = 0
  let firstPatch
  let submission
  let finished = false

  function event(type, fields = {}) {
    if (finished) throw new Error('Run already closed')
    const worker = workers.get(fields.worker_id)
    const record = {
      ...fields, run_id: runId, event_no: serial + 1, type,
      at_utc: new Date().toISOString(), elapsed_ms: Math.floor(performance.now() - origin),
      worker_id: fields.worker_id ?? null, parent_id: fields.parent_id ?? worker?.parent_id ?? null,
      stage: fields.stage ?? worker?.stage ?? null, status: fields.status ?? null,
    }
    appendFileSync(journal, JSON.stringify(record) + '\n', { flag: serial ? 'a' : 'ax', flush: true })
    serial++
    if (type === 'handoff') handoffs++
    if (type === 'patch') firstPatch ??= record.elapsed_ms
    if (type === 'submission') submission ??= record.elapsed_ms
    return record
  }

  const launched = event('run_start', { attempt_id: row.attempt_id, model, trigger, limits })

  function active(workerId) {
    const worker = workers.get(workerId)
    if (!worker || worker.end_ms != null) throw new Error(`No active worker ${workerId}`)
    return worker
  }

  function start(workerId, { parent_id, role, stage, root_map_loaded }) {
    if (workers.has(workerId)) throw new Error(`Duplicate worker ${workerId}`)
    const worker = {
      run_id: runId, worker_id: workerId, parent_id, role, stage, model,
      requested_trigger_tokens: trigger, root_map_loaded, completed_compactions: 0,
    }
    worker.start_ms = event('worker_start', worker).elapsed_ms
    workers.set(workerId, worker)
    if (role !== 'lead') maxHelpers = Math.max(maxHelpers, ++activeHelpers)
  }

  function end(workerId, status) {
    const worker = active(workerId)
    worker.end_ms = event('worker_end', { worker_id: workerId, status }).elapsed_ms
    worker.status = status
    if (worker.role !== 'lead') activeHelpers--
  }

  function stage(workerId, stage) {
    const worker = active(workerId)
    event('stage', { worker_id: workerId, stage })
    worker.stage = stage
  }

  function usage(workerId, fields) {
    const worker = active(workerId)
    const record = event('usage', {
      worker_id: workerId, event_type: 'usage', completed_compactions: 0,
      cumulative_input_tokens:count(fields.cumulative_input_tokens),
      cumulative_cached_input_tokens:count(fields.cumulative_cached_input_tokens),
      cumulative_output_tokens:count(fields.cumulative_output_tokens),
      input_tokens: count(fields.input_tokens), cached_input_tokens: count(fields.cached_input_tokens),
      output_tokens: count(fields.output_tokens), window_tokens: count(fields.window_tokens) || undefined,
    })
    usageEvents.push(record)
    for (const key of ['input_tokens', 'cached_input_tokens', 'output_tokens']) {
      // Distinguish no reports yet from a missing field in a previous report.
      const previous = Object.hasOwn(worker, key) ? worker[key] : 0
      worker[key] = previous == null || record[key] == null ? undefined : previous + record[key]
    }
    if (worker.input_tokens == null) {
      worker.peak_input_tokens = undefined
      worker.window_tokens = undefined
    } else if (worker.peak_input_tokens == null || record.input_tokens > worker.peak_input_tokens) {
      worker.peak_input_tokens = record.input_tokens
      worker.window_tokens = record.window_tokens
    }
    // Keep charging known deltas even if a missing measurement spoils a total.
    spent.input += record.input_tokens ?? 0
    spent.output += record.output_tokens ?? 0
    if (!limitHit && (spent.input >= limits.input || spent.output >= limits.output)) {
      limitHit = true
      const reason = spent.input >= limits.input ? 'input_token_limit' : 'output_token_limit'
      event('limit', { worker_id: workerId, reason, ...spent })
      onLimit(reason)
    }
  }

  function compaction(workerId) {
    const worker = active(workerId)
    usageEvents.push(event('compaction', {
      worker_id: workerId, event_type: 'compaction', completed_compactions: 1,
    }))
    worker.completed_compactions++
  }

  function source(workerId, {
    tool, source_revision, path, start_line, end_line, args_json, output_chars, status, content_hash, excerpts,
  }) {
    active(workerId)
    // Keep only the lookup metadata, never a tool response body.
    calls.push(event('source', {
      worker_id: workerId, tool, source_revision, path, start_line, end_line,
      args_json: typeof args_json === 'string' ? args_json : JSON.stringify(args_json),
      output_chars, status, content_hash, excerpts,
    }))
  }

  function finish(fields = {}) {
    for (const worker of workers.values()) {
      if (worker.end_ms == null) end(worker.worker_id, 'interrupted')
    }
    if ([...workers.values()].some(w => w.input_tokens == null || w.output_tokens == null ||
        w.window_tokens == null)) {
      fields = {...fields, protocol_deviation: fields.protocol_deviation || 'incomplete_usage'}
    }
    const terminal = event('run_end', fields)
    finished = true
    const result = {
      attempt_id: row.attempt_id, block: row.block, mission: row.mission,
      workflow_id: row.workflow_id, workflow: row.workflow, repo_setup: row.repo_setup,
      compaction: row.compaction, baseline_id: row.baseline_id, same_setup_codex_id: row.same_setup_codex_id,
      manifest_path: 'manifest.json', events_path: 'events.jsonl',
      ...fields, run_id: runId, started_at_utc: launched.at_utc, ended_at_utc: terminal.at_utc,
      first_patch_ms: firstPatch, submission_ms: submission, wall_ms: terminal.elapsed_ms,
      handoffs, max_parallel_helpers: maxHelpers,
      ...teamMetrics(workers, calls, row.repo_setup),
      ...(fields.never_started ? {wall_ms: undefined, started_at_utc: undefined} : {}),
    }
    writeTable(dir, 'workers', [...workers.values()])
    writeTable(dir, 'usage_events', usageEvents)
    writeTable(dir, 'source_calls', calls)
    const keys = writeTable(dir, 'raw_results', [result])
    return Object.fromEntries(keys.map(key => [key, result[key] ?? '']))
  }

  return { event, start, end, stage, usage, compaction, source, finish }
}
