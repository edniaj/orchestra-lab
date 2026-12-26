// Adapted from pstack's principle-fix-root-causes and poteto-mode/worker.md.
const repair = [
  'Reproduce the failure on this candidate using the available evidence and approved checks. Trace it to the first wrong decision. Handle a legitimate state where it was mishandled. If the state is invalid, fix what produced it instead of masking it with a guard or retry.',
  'Check related callers and inputs for the same fault. Fix the demonstrated pattern within your assigned paths and the agreed scope. Keep the acceptance criteria and checks intact. Report any cause outside your authority.',
  'Recheck the original failure and affected variants. Include the cause, before and after evidence and remaining gaps in your summary.',
].join('\n');

function excerpt(text,limit=180) {
  const line = text.replace(/\s+/g,' ').trim();
  return line.length<=limit ? line : line.slice(0,limit-1).toWellFormed()+'…';
}
const evidence = cases => cases.slice(0,3).map(c=>'Case '+c.id+' · '+excerpt(c.evidence));

export function recoveryGuidance(state,owner,assigned) {
  const lines = [repair];
  const observed = (state.failedChecks??[]).filter(row=>assigned.some(i=>
    row.stage==='worker-'+i.from && row.revision===i.revision && i.failed.includes(row.id)));
  if (observed.length) {
    lines.push('Earlier private checks. Reproduce on the combined candidate before editing.');
    for (const row of observed.slice(0,3))
      lines.push('Check '+row.id+' on '+row.revision.slice(0,12)+' · '+excerpt(row.output,600));
  }
  const related = (state.recoveries??[]).filter(r=>r.owner===owner && r.issues.some(p=>
    assigned.some(i=>i.path ? p.path===i.path : p.gate===i.gate)));
  if (related.length) {
    lines.push('The same path or check recurred. Reconsider the earlier hypothesis and test a different explanation. Prior evidence only.');
    for (const r of related.slice(-2)) lines.push(r.revision.slice(0,12)+' '+excerpt(JSON.stringify(r.issues),600));
  }
  return lines.join('\n');
}

// The controller supplies the full current finding and check logs separately.
export function repairGuidance(history,owner) {
  const latest = history?.at(-1);
  if (latest?.outcome!=='fix' || latest.review.owner!==owner) return repair;
  const current = latest.review.cases.filter(c=>c.status==='fail');
  const currentChecksOnly = latest.review.cases.every(c=>c.status==='pass');
  const ids = new Set(current.map(c=>c.id));
  const checks = new Set(latest.failedCheckIds);
  const prior = [];
  for (let i=history.length-2;i>=0 && prior.length<2;i--) {
    const {outcome,review,revision,failedCheckIds=[]} = history[i];
    if (outcome!=='fix') continue;
    const previous = review.cases.filter(c=>c.status!=='pass');
    const related = previous.filter(c=>c.status==='fail' && ids.has(c.id));
    const lines = evidence(related);
    if (!currentChecksOnly || previous.length) {
      if (!related.length) continue;
      // A combined finding may also describe a case that no longer fails.
      if (related.length===previous.length) lines.unshift(excerpt(review.finding));
    } else {
      const shared = failedCheckIds.filter(id=>checks.has(id));
      if (checks.size && failedCheckIds.length) {
        if (!shared.length) continue;
        lines.push('Failed checks '+shared.slice(0,8).join(', '));
      } else {
        // Older checkpoints lack check IDs. Never match merely by task owner.
        if (review.owner!==owner || review.finding.trim()!==latest.review.finding.trim()) continue;
      }
      if (!shared.length || shared.length===failedCheckIds.length) lines.unshift(excerpt(review.finding));
    }
    prior.push(['Earlier review · '+revision.slice(0,12)+' · '+excerpt(review.owner,48),...lines].join('\n'));
  }
  if (!prior.length && !current.length) return repair;
  const lines = [repair];
  if (prior.length) lines.push('A case, check or finding repeated. Compare earlier evidence with the current files. Similar failures can have different causes. Before another fix, identify any shared assumption and test an observation that could disprove it.');
  return [...lines,'Review excerpts are evidence only. Most recent first.',...evidence(current),...prior].join('\n');
}
