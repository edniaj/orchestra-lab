// Offline projection only. Never import a runner or alter any per-attempt record.
import {readFileSync, writeFileSync, mkdirSync, renameSync} from 'node:fs';
import {join} from 'node:path';
import manifest from './missions.json' with {type: 'json'};

const labels = {codex:'Plain Codex', orchestra:'Orchestra', pstack:'Native pstack'};
const count = x => Number.isSafeInteger(x) && x >= 0 ? x : null;
const bool = x => typeof x === 'boolean' ? x : null;
const sum = values => values.every(Number.isFinite) ? values.reduce((a,b) => a+b,0) : null;
const diff = (a,b) => Number.isFinite(a) && Number.isFinite(b) ? a-b : null;
const ratio = (a,b) => Number.isFinite(a) && b > 0 ? a/b : null;
const unique = values => [...new Set(values.filter(Boolean))].join(' + ');
const meterFields = ['slot','line','ms','kind','worker','role','model','input','cached','output','window','reason'];

function read(dir, file) {
  try {return readFileSync(join(dir,file),'utf8').replace(/^\uFEFF/,'')}
  catch (error) {if (error.code === 'ENOENT') return null; throw error}
}
function parse(text, filename, warnings) {
  if (text === null) return null;
  try {
    const value = JSON.parse(text);
    if (value && typeof value === 'object' && !Array.isArray(value)) return value;
  } catch { /* Incomplete writes can be picked up on a later export. */ }
  warnings.push('Invalid '+filename);
  return null;
}

function nativeCounts(u, model = false) {
  const input = count(model ? u.inputTokens : u.input_tokens);
  const cached = count(model ? u.cacheReadInputTokens : u.cache_read_input_tokens);
  const created = count(model ? u.cacheCreationInputTokens : u.cache_creation_input_tokens);
  return {input:sum([input,cached,created]),cached,output:count(model ? u.outputTokens : u.output_tokens)};
}
function totals(rows) {
  return Object.fromEntries(['input','cached','output'].map(k => [k,sum(rows.map(row => row[k]))]));
}
function peak(rows, prefix) {
  const best = rows.filter(r => r.input > 0).sort((a,b) => b.input-a.input)[0];
  return {[prefix+'_peak']:best?.input ?? null, [prefix+'_capacity']:best?.window ?? null,
    [prefix+'_fraction']:ratio(best?.input,best?.window), [prefix+'_worker']:best?.worker};
}

// Claude reports uncached, cache writes and cache reads separately. The stream is
// useful for peaks and attribution, but the final aggregate wins for team totals.
function measure(slot, arm, model, events, complete, warnings, ledger) {
  const native = arm === 'pstack';
  const result = native && events.findLast(e => e.kind === 'result');
  const models = result?.modelUsage ?? {};
  const perModel = Object.values(models).filter(Boolean).map(x => nativeCounts(x,true));
  const reported = result?.usage ? nativeCounts(result.usage) : {};
  const fallback = perModel.length ? totals(perModel) : {};
  const rows = [];
  let compactions = 0;
  let issue = events.some(e => /meter[-_]issue/.test(e.kind));
  for (const e of events) {
    if (!['usage','compaction','result','meter-issue'].includes(e.kind)) continue;
    const worker = e.worker ?? e.workerId;
    const main = arm === 'orchestra' ? !/^(researcher|build|fix)-/.test(worker) : worker === 'lead';
    const entry = {slot,line:e.line,ms:count(e.ms),kind:e.kind,worker,role:worker ? main ? 'main':'helper' : null,
      model:e.model ?? model};
    if (e.kind === 'usage') {
      const capacity = models[entry.model]?.contextWindow;
      Object.assign(entry, {input:count(e.input),cached:count(e.cached),output:count(e.output),
        window:count(e.window ?? capacity) || null});
      if (!worker || entry.input === null || entry.cached === null || entry.output === null ||
          entry.cached > entry.input) issue = true;
      rows.push(entry);
    } else if (e.kind === 'compaction') compactions++;
    else if (e.kind === 'meter-issue') entry.reason = e.reason;
    else {
      if (!native) continue;
      // Never sum these summary rows with the per-event deltas.
      entry.role = 'team';
      entry.model = unique(Object.keys(e.modelUsage ?? {})) || model;
      if (e === result) {
        for (const field of ['input','cached','output']) entry[field] = fallback[field] ?? reported[field];
      } else if (e.usage) Object.assign(entry,nativeCounts(e.usage));
    }
    ledger.push(entry);
  }
  const main = rows.filter(e => e.role === 'main');
  const helpers = rows.filter(e => e.role === 'helper');
  if (!main.some(e => e.input > 0)) issue = true;
  if (events.some(e => e.role && e.workerId && !rows.some(r => r.worker === e.workerId))) issue = true;
  const splitOK = complete && !issue && !warnings.some(s => s.includes('events.jsonl'));
  const stream = totals(rows);
  const team = {};
  for (const field of ['input','cached','output']) {
    team[field] = native && complete ? fallback[field] ?? reported[field] ?? null : splitOK ? stream[field] : null;
    if (native && reported[field] != null && fallback[field] != null && reported[field] !== fallback[field])
      warnings.push('Native result and model totals differ for '+field);
  }
  if (!splitOK && (complete || events.length)) warnings.push('Incomplete event telemetry');
  if (native && (complete || events.length)) {
    if (Object.values(team).includes(null)) warnings.push('Missing native totals');
    else if (['input','cached','output'].some(k => stream[k] !== team[k]))
      warnings.push('Native stream differs from final totals');
  }
  const a = splitOK ? totals(main) : {};
  const b = splitOK ? totals(helpers) : {};
  const windows = rows.filter(r => r.input > 0);
  if (windows.some(r => !r.window)) warnings.push('Missing window capacity');
  return {
    usage_source:native && result && complete ? 'native result' : !native && splitOK ? 'usage events' : null,
    worker_usage:splitOK ? native ? 'approximate' : 'measured' : null,
    observed_models:unique([...Object.keys(models),...rows.map(r => r.model)]),
    ...peak(splitOK ? main : [],'lead'), ...peak(splitOK ? helpers : [],'helper'), ...peak(splitOK ? rows : [],'max'),
    lead_input:a.input ?? null, helper_input:b.input ?? null, lead_output:a.output ?? null, helper_output:b.output ?? null,
    team_input:team.input, cached_input:team.cached, uncached_input:diff(team.input,team.cached),
    team_output:team.output, team_tokens:sum([team.input,team.output]),
    compactions:splitOK ? compactions : null, helpers:splitOK ? new Set(helpers.map(e => e.worker)).size : null,
  };
}

function attempt(root,{mission,arm},ledger) {
  const slot = mission+'-'+arm, dir = join(root,slot);
  const warnings = [];
  const get = file => parse(read(dir,file),file,warnings);
  const assignment = get('assignment.json'), result = get('result.json'), grade = get('grade.json');
  const raw = read(dir,'events.jsonl');
  const events = [];
  for (const [i,line] of (raw ?? '').split('\n').entries()) {
    if (!line.trim()) continue;
    const event = parse(line,'events.jsonl line '+(i+1),warnings);
    if (event) events.push({...event,line:i+1});
  }
  const started = Boolean(assignment || result || grade || raw || warnings.length);
  const mismatch = [assignment,result].some(r => r && (r.id !== mission || r.arm !== arm)) ||
    ['revision','request_sha256','model'].some(key => assignment?.[key] && result?.[key] &&
      assignment[key] !== result[key]);
  if (mismatch) warnings.push('Mismatched slot identity');
  if (result && !assignment) warnings.push('Missing assignment');
  const offline = result?.cause==='infrastructure';
  if(offline)warnings.push('Host or transport failed. No performance score.');
  const submitted = mismatch ? null : bool(result?.submitted);
  const detected = count(grade?.faults_detected), total = count(grade?.faults_total);
  const graded = !offline && submitted !== null && bool(grade?.one_shot_pass) !== null && detected !== null &&
    total > 0 && detected <= total;
  if (grade && !graded && !offline) warnings.push('Incomplete or unlinked grade');
  const pass = offline ? null : submitted === false ? false : graded ? grade.one_shot_pass : null;
  const outcome = !started ? 'pending' : offline ? 'infrastructure' : mismatch || (result && submitted === null) ? 'invalid'
    : !result ? 'started' : !submitted ? 'failed' : !graded ? 'awaiting grade' : pass ? 'pass' : 'fail';
  const elapsed = count(result?.elapsed_ms), verification = count(grade?.verification_ms);
  const model = result?.model ?? assignment?.model;
  if (result && elapsed === null || graded && verification === null) warnings.push('Incomplete timing');
  const playbook = events.some(e => e.kind === 'playbook') || (bool(result?.playbook) ?? null);
  if (arm === 'pstack' && submitted && !playbook) warnings.push('No recorded native playbook read');
  const row = {
    slot,mission,title:manifest.missions.find(m => m.id === mission).title, arm,model,
    outcome,started,status:result?.status,cause:result?.cause,submitted,graded,one_shot_pass:pass,
    faults_detected:graded ? detected : null,faults_total:graded ? total : null,
    credited_faults:graded ? submitted ? detected : 0 : null,
    grader_pass:bool(grade?.diagnostic_pass) ?? bool(grade?.one_shot_pass),public_pass:bool(grade?.public?.passed),
    private_pass:bool(grade?.private?.passed),regression_added:bool(grade?.regression_added),
    regression_detects:bool(grade?.regression_detects),checks_passed:count(grade?.checks_passed),
    checks_failed:count(grade?.checks_failed),playbook,
    files_changed:Array.isArray(result?.changes) ? result.changes.length : null,
    report_present:result ? typeof result.report === 'string' && Boolean(result.report.trim()) : null,
    elapsed_ms:elapsed,verification_ms:verification,verified_ms:pass ? sum([elapsed,verification]) : null,
    ...measure(slot,arm,model,events,Boolean(result) && !mismatch,warnings,ledger),
    warnings:warnings.join(' / '),
  };
  return row;
}

function compare(rows) {
  const fields = ['credited_faults','lead_peak','max_peak','team_input','team_output','team_tokens'];
  for (const row of rows) {
    const base = rows.find(r => r.mission === row.mission && r.arm === manifest.baseline);
    const paired = row.one_shot_pass !== null && base.one_shot_pass !== null;
    row.pass_delta = paired ? Number(row.one_shot_pass)-Number(base.one_shot_pass) : null;
    for (const key of fields)
      row[key+'_delta'] = key === 'credited_faults' && base.faults_total !== row.faults_total
        ? null : diff(row[key],base[key]);
  }
}

function summary(rows) {
  // Compare like-for-like missions while results are arriving. Failed submissions
  // stay in the denominator. Raw grades on unsubmitted edits are diagnostic only.
  const matched = manifest.missions.filter(m => {
    const set = rows.filter(r => r.mission === m.id);
    return set.every(r => r.graded && r.faults_total === set[0].faults_total);
  }).map(m => m.id);
  const arms = Object.keys(labels).map(arm => {
    const group = rows.filter(r => r.arm === arm);
    const active = group.filter(r => r.started);
    const graded = group.filter(r => r.graded);
    const verified = group.filter(r => r.one_shot_pass);
    const ranked = group.filter(r => matched.includes(r.mission));
    const total = (key,list=active) => list.length ? sum(list.map(r => r[key])) : null;
    const mean = (key,list=active) => ratio(total(key,list),list.length);
    const values = {};
    for (const key of ['lead_input','helper_input','team_input','cached_input','uncached_input',
        'team_output','team_tokens','compactions']) values[key] = total(key);
    return {
      arm,model:unique(group.map(r => r.model)),observed_models:unique(group.map(r => r.observed_models)),
      planned:group.length,started:active.length,
      submitted:group.filter(r => r.submitted).length,graded:graded.length,passes:verified.length,
      failed:group.filter(r => r.one_shot_pass === false).length,
      unresolved:group.filter(r => r.one_shot_pass === null).length,
      pass_rate_lower:ratio(verified.length,active.length),
      pass_rate_upper:ratio(active.filter(r => r.one_shot_pass !== false).length,active.length),
      faults_detected:total('credited_faults',graded),faults_total:total('faults_total',graded),
      matched:matched.length,matched_passes:ranked.filter(r => r.one_shot_pass).length,
      matched_faults:total('credited_faults',ranked),matched_faults_total:total('faults_total',ranked),
      mean_lead_peak:mean('lead_peak'),mean_max_peak:mean('max_peak'),...values,
      tokens_per_pass:active.every(r => r.one_shot_pass !== null) ? ratio(values.team_tokens,verified.length) : null,
      mean_verified_ms:mean('verified_ms',verified),
      usage_complete:active.length ? active.every(r => r.worker_usage && r.team_tokens != null) : null,
    };
  });
  const order = (a,b) => b.matched_passes-a.matched_passes || b.matched_faults-a.matched_faults;
  const base = arms.find(r => r.arm === manifest.baseline);
  for (const r of arms.sort(order)) {
    r.rank = matched.length ? arms.findIndex(x => order(r,x) === 0)+1 : null;
    r.matched_pass_delta = matched.length ? r.matched_passes-base.matched_passes : null;
    r.matched_fault_delta = diff(r.matched_faults,base.matched_faults);
  }
  return arms;
}

function csv(rows,fields=Object.keys(rows[0])) {
  const quote = x => {
    const s = String(x ?? '');
    return /[",\r\n]/.test(s) ? '"'+s.replaceAll('"','""')+'"' : s;
  };
  return [fields.join(','),...rows.map(row => fields.map(k => quote(row[k])).join(','))].join('\r\n')+'\r\n';
}
const escape = text => String(text).replaceAll('&','&amp;').replaceAll('<','&lt;')
  .replaceAll('>','&gt;').replaceAll('"','&quot;');
const number = x => x == null ? '—' : Math.round(x).toLocaleString('en-US');
const delta = x => x > 0 ? '+'+number(x) : number(x);
const fraction = (a,b) => a == null || b == null ? '—' : number(a)+' / '+number(b);
const seconds = ms => ms == null ? '—' : number(ms/1000)+' s';
const yes = value => value == null ? '—' : value ? 'Yes' : 'No';

function table(rows,columns) {
  const header = columns.map(([title])=>'<th scope="col"><button>'+title+'</button></th>').join('');
  const body = rows.map(row => '<tr>'+columns.map(([,key,format]) => {
    const value = row[key];
    const label = format ? format(value,row) : typeof value === 'number' ? number(value) : escape(value ?? '—');
    return '<td data-value="'+escape(value ?? '')+'">'+label+'</td>';
  }).join('')+'</tr>').join('');
  return '<div class="scroll"><table><thead><tr>'+header+'</tr></thead><tbody>'+body+'</tbody></table></div>';
}
function page(rows,arms) {
  const graded = rows.filter(r=>r.graded).length;
  const matched = arms[0].matched;
  const pending = rows.filter(r=>!r.started).length;
  const label = ['System','arm',x=>labels[x]];
  const grade = (x,r) => fraction(x,r.faults_total);
  const attempt = ['Mission','mission',(x,r)=>escape(x+' · '+r.title)];
  const status = ['Outcome','outcome',x=>'<b class="'+(x==='pass'?'yes':x.startsWith('fail')?'no':'')+'">'+
    escape(x==='failed' ? 'no submission' : x)+'</b>'];
  const readings = ['Worker data','worker_usage',(x,r) => escape(x || (r.started ? 'incomplete':'—'))];
  const evidence = (value,r) => [r.status && '<a href="'+value+'/result.json">Result</a>',
    r.graded && '<a href="'+value+'/grade.json">Grade</a>'].filter(Boolean).join(' · ') || '—';
  const peakCell = (x,capacity) => number(x)+(capacity ? ' <small>'+Math.round(100*x/capacity)+'%</small>' : '');
  return `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Workflow comparison · First attempts</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f6f7f5;color:#192e34;font:15px/1.5 system-ui,sans-serif}
main{max-width:1580px;margin:auto;padding:clamp(18px,4vw,62px)}h1{font-size:clamp(27px,4vw,44px);line-height:1.15;letter-spacing:-.04em;margin:8px 0}
h2{font-size:21px;margin:34px 0 8px}p{max-width:105ch;margin:8px 0 16px;color:#415a61}
nav{display:flex;flex-wrap:wrap;gap:18px}a{color:#006b63;text-underline-offset:3px}header{font-weight:650;color:#006b63}
.scroll{overflow:auto;border:1px solid #d6e0dd;background:white;border-radius:9px}
table{width:100%;border-spacing:0;white-space:nowrap;font-size:14px;font-variant-numeric:tabular-nums}
td,th{text-align:right;padding:10px 13px;border-bottom:1px solid #e8eeec}th{background:#e7efed}
tr:last-child td{border:none}tr:hover td{background:#eef6f2}th:first-child,td:first-child{text-align:left;position:sticky;left:0;z-index:1}
td:first-child{background:white;font-weight:600}button{color:inherit;cursor:pointer;font:inherit;padding:0;border:0;background:none}
button:after{content:' ↕';color:#69817a}th[aria-sort=ascending] button:after{content:' ↑'}th[aria-sort=descending] button:after{content:' ↓'}
small{color:#596d71}b{color:#695717}.yes{color:#007055}.no{color:#a43720}details{margin:16px 0}summary{cursor:pointer}
</style></head><body><main>
<header>FIRST ATTEMPTS &nbsp; / &nbsp; ${graded} of ${rows.length} graded &nbsp; · &nbsp; ${pending} pending launch</header>
<h1>Three workflows across six missions</h1>
<p>Plain Codex is the baseline. Orchestra runs on Codex. Native pstack runs on Claude with a different model and tool environment. The comparison measures whole systems. Both the model and workflow can affect the result.</p>
<nav><a href="scorecard.csv">First attempts CSV</a><a href="by_arm.csv">System totals CSV</a><a href="usage.csv">Usage events CSV</a></nav>
<h2>${matched===manifest.missions.length?'Rankings':'Provisional comparison'} · ${matched} matched missions</h2>
<p>Ranking uses verified deliveries first, then faults caught by submitted tests. Only missions graded for all three systems count here. Ties share rank. Time and tokens carry no weight. Deltas compare with Plain Codex. Select any column to sort.</p>
${table(arms,[['Rank','rank'],label,['Lead model','model',x=>escape(x || '—')],['Passes','matched_passes',(x,r)=>r.matched?fraction(x,r.matched):'—'],
    ['Δ passes','matched_pass_delta',delta],['Faults caught','matched_faults',(x,r)=>fraction(x,r.matched_faults_total)],
    ['Δ faults','matched_fault_delta',delta],['All starts','started'],['All graded','graded'],['All passes','passes'],['All failures','failed']])}
<h2>Every first attempt</h2>
<p>Pass requires submission, public and private checks and regression detection. Fail means a graded submission missed a requirement. Unsubmitted edits can receive a diagnostic grade but earn no credit. Verified time adds submission and grading durations, excluding queue time.</p>
${table(rows,[attempt,label,status,['Runner','status'],['Faults credited','credited_faults',grade],['Δ faults','credited_faults_delta',delta],
    ['Public','public_pass',yes],['Private','private_pass',yes],['Regression','regression_detects',yes],
    ['Playbook read','playbook',yes],['Attempt','elapsed_ms',seconds],['Verified','verified_ms',seconds],['Evidence','slot',evidence]])}
<h2>Context and token use</h2>
<p>Main peak is the largest single input across lead sessions. Orchestra counts research leads, planning and review as main, with researchers, builders and repairs as helpers. Max includes every worker. Percentages use each peak’s own reported capacity. Cached reads count once in input.</p>
${table(arms,[label,['Mean main peak','mean_lead_peak'],['Mean max peak','mean_max_peak'],['Main input','lead_input'],
    ['Helper input','helper_input'],['Team input','team_input'],['Cached','cached_input'],['Output','team_output'],
    ['Team tokens','team_tokens'],['Tokens per pass','tokens_per_pass'],['Compactions','compactions']])}
<p>System totals include all started attempts. A dash marks missing or inapplicable data. Native pstack totals use the final report. Its worker split and peaks are approximate, and tokenizers differ by model. Usage CSV result rows summarize the stream and must be excluded when adding event deltas.</p>
${table(rows,[attempt,label,['Main peak','lead_peak',(x,r)=>peakCell(x,r.lead_capacity)],['Max peak','max_peak',(x,r)=>peakCell(x,r.max_capacity)],
    ['Main input','lead_input'],['Helper input','helper_input'],['Team input','team_input'],['Cached','cached_input'],
    ['Output','team_output'],['Team tokens','team_tokens'],['Δ tokens','team_tokens_delta',delta],['Compactions','compactions'],readings])}
${rows.some(r=>r.warnings)?'<details open><summary>Data quality notes</summary><ul>'+rows.filter(r=>r.warnings).map(r=>'<li>'+escape(r.slot+' · '+r.warnings)+'</li>').join('')+'</ul></details>':''}
<p>All four requests were bundled at the start. This study uses default compaction. The grade covers automated checks. The accuracy of written handoffs requires separate review.</p>
</main><script>
for (const table of document.querySelectorAll('table')) {
  [...table.querySelectorAll('th')].forEach((th,i)=>th.querySelector('button').onclick=()=>{
    const ascending=th.getAttribute('aria-sort')!=='ascending';
    table.querySelectorAll('th').forEach(h=>h.removeAttribute('aria-sort'));
    th.setAttribute('aria-sort',ascending?'ascending':'descending');
    const body=table.tBodies[0], value=row=>row.cells[i].dataset.value;
    const rows=[...body.rows].sort((a,b)=>{
      const x=value(a),y=value(b);
      if(!x||!y)return Number(!x)-Number(!y);
      const n=Number(x)-Number(y);
      return (ascending?1:-1)*(Number.isNaN(n)?x.localeCompare(y):n);
    });
    body.append(...rows);
  });
}
</script></body></html>\n`;
}

export function exportResults(root = join(import.meta.dirname,'results')) {
  const usage = [];
  const rows = manifest.proposed_slots.map(slot => attempt(root,slot,usage));
  compare(rows);
  const arms = summary(rows);
  const files = {'scorecard.csv':csv(rows),'by_arm.csv':csv(arms),'usage.csv':csv(usage,meterFields),'index.html':page(rows,arms)};
  mkdirSync(root,{recursive:true});
  for (const [name,contents] of Object.entries(files)) {
    const file = join(root,name), tmp = file+'.'+process.pid+'.tmp';
    writeFileSync(tmp,contents,'utf8');
    renameSync(tmp,file);
  }
  return {rows,arms,usage};
}

if (import.meta.main) {
  const {rows} = exportResults();
  console.log(rows.filter(r=>r.started).length+' started, '+rows.filter(r=>r.graded).length+' graded, '+rows.filter(r=>r.one_shot_pass).length+' passed.');
}
