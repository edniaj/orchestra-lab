import {validPath, validateTree} from './snapshot.mjs';
import {difficulties} from './effort.mjs';

export const filled = s => typeof s === 'string' && !!s.trim();
export function requireThat(ok, message) {
  if (!ok) throw Object.assign(Error(message),{invalidResponse:true});
}
const list = (xs, predicate) => Array.isArray(xs) && xs.length > 0 && xs.every(predicate);
export function validateBrief(b, frameOnly = false) {
  requireThat(filled(b?.request), 'Provide the original request');
  requireThat(Array.isArray(b.corrections ?? []) && (b.corrections ?? []).every(filled), 'Expected a list of corrections');
  requireThat(filled(b.model) && ['low','medium','high','xhigh','adaptive'].includes(b.effort), 'Specify the installed Codex model and reasoning effort (low, medium, high, xhigh or adaptive)');
  if (frameOnly) return;
  requireThat(b.confirmed === true, 'Confirm or correct the framing before investigating the repository');
  requireThat(filled(b.repo) && list(b.cases,filled), 'Provide the Git root and observable acceptance cases');
  requireThat(list(b.checks,a => list(a, x => filled(x) && !x.includes('\0'))), 'Provide check commands as argv arrays');
  requireThat(Number.isSafeInteger(b.retries) && b.retries >= 0, 'Specify a nonnegative repair budget');
}
export function owner(b) {
  return [b.request,...(b.corrections ?? []).map(c => 'Owner correction\n'+c)].join('\n\n');
}
export function delivery(b) {
  return 'Confirmed acceptance cases (zero-based)\n'+JSON.stringify(b.cases)+
    '\nApproved checks (zero-based)\n'+JSON.stringify(b.checks);
}

export function parseAnswer(raw) {
  const text = raw.trim().replace(/^```(?:json)?\s*([\s\S]*?)\s*```$/i,'$1');
  let result;
  try {result=JSON.parse(text);}
  catch(error){throw Object.assign(error,{invalidResponse:true});}
  requireThat(result && typeof result === 'object' && !Array.isArray(result),'Expected a JSON object');
  // JSON.parse accepts repeated keys and keeps only the last value. A later
  // "pass" must never erase a "blocked", including inside a case record.
  // Syntax is already valid, so only object boundaries and keys matter here.
  const levels=[];
  for(const [token] of text.matchAll(/"(?:[^"\\]|\\.)*"\s*:?|[{}]/g)){
    if(token==='{')levels.push(new Set());
    else if(token==='}')levels.pop();
    else if(token.endsWith(':')){
      const key=JSON.parse(token.slice(0,-1));
      requireThat(!levels.at(-1).has(key),'Duplicate JSON key: '+key);
      levels.at(-1).add(key);
    }
  }
  return result;
}

export function builderReport(raw) {
  try {
    const report = parseAnswer(raw);
    if (['complete','blocked'].includes(report.status) && filled(report.summary) &&
        Object.keys(report).length === 2) return report;
  } catch { /* An unreadable report cannot authorize merging private edits. */ }
  return {status:'blocked',summary:'Invalid builder report. Expected a status and summary.'};
}

// patterns/lanes + parallel/planning. No agent gets another agent's files.
export function validatePlan(plan,b,base) {
  requireThat(filled(plan?.contract) && filled(plan.assumption) && list(plan.tasks,t=>!!t),'Incomplete contract or assignments');
  const design = option=>filled(option) || (option && typeof option==='object' &&
    !Array.isArray(option) && Object.values(option).some(filled));
  requireThat(Array.isArray(plan.options) && [0,2].includes(plan.options.length) && plan.options.every(design),
    'Expected two interface options or none for an existing interface');
  const ids = new Set(), paths = new Set(), cases = new Set();
  for (const task of plan.tasks) {
    requireThat(typeof task.id === 'string' && /^[a-z][a-z0-9_-]*$/i.test(task.id) && !ids.has(task.id) &&
      filled(task.goal) && Array.isArray(task.after), 'Invalid or duplicate task');
    ids.add(task.id);
    if (b.effort==='adaptive') requireThat(difficulties.includes(task.difficulty),'Missing or invalid difficulty for '+task.id);
    requireThat(list(task.writes,filled), 'Each task needs exact file names');
    for (const path of task.writes) {
      requireThat(!paths.has(validPath(path)), 'Overlapping file ownership');
      paths.add(path);
    }
    for (const key of ['cases','checks']) {
      requireThat(list(task[key],i=>Number.isSafeInteger(i) && i >= 0 && i < b[key].length), 'Unknown or missing '+key);
    }
    for (const i of task.cases) cases.add(i);
  }
  validateTree(new Map([...base.keys(),...paths].map(p=>[p,Buffer.alloc(0)])));
  requireThat(cases.size === b.cases.length, 'Unassigned acceptance case');
  const done = new Set(), waves = [];
  while (done.size < ids.size) {
    const ready = plan.tasks.filter(t=>!done.has(t.id) && t.after.every(id=>done.has(id)));
    requireThat(ready.length,'Dependency cycle or unknown owner');
    waves.push(ready);
    for (const t of ready) done.add(t.id);
  }
  return waves;
}

// patterns/verify and poteto/handoff. A failing check always overrides a positive opinion.
export function verdict(review,b,checks,plan) {
  requireThat(Array.isArray(review?.cases) && review.cases.length === b.cases.length &&
    review.cases.every((c,i)=>c?.id === i && ['pass','fail','unknown'].includes(c.status) && filled(c.evidence)),
    'Incomplete or unsupported verification');
  const pass = review.cases.every(c=>c.status === 'pass') && checks.length === b.checks.length &&
    checks.every(c=>c.code === 0);
  if (pass && review.status === 'pass') return 'pass';
  if (review.status === 'fix' && filled(review.finding) && plan.tasks.some(t=>t.id === review.owner)) {
    if (b.effort==='adaptive') requireThat(difficulties.includes(review.difficulty),'Missing or invalid repair difficulty');
    return 'fix';
  }
  return 'blocked';
}
