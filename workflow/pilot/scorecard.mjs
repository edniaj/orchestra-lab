// Refresh all matched comparisons from their existing offline graders. No live inference.
import {execFileSync} from 'node:child_process';
import {writeFileSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {compare,groupComparisons,table} from './baseline.mjs';
const run=script=>execFileSync(process.execPath,[fileURLToPath(new URL(script,import.meta.url)),'--baseline-rows'],
  {windowsHide:true,encoding:'utf8'}).trim().split(/\r?\n/).map(JSON.parse);
const save=(name,text)=>writeFileSync(new URL(name,import.meta.url),text+'\n');
const django=run('django/score.mjs');
const ledger=run('score-normal.mjs');
const historical=run('score.mjs');
const tracker=run('jobs/score-digest.mjs').filter(r=>r.id==='digest').map(r=>({
  ...r,study:'tracker',condition:'default',role:r.role==='direct'?'codex':r.role,
  score:Number(r.whole),possible:1
}));
const rows=[...django,...ledger,...historical,...tracker];
const summaries=groupComparisons(rows);
const pairs=[...Map.groupBy(rows,r=>JSON.stringify([r.study,r.condition,r.id])).values()]
  .flatMap(group=>compare(group).map(r=>({caseId:group[0].id,task:group[0].task||group[0].id,...r})));
const csv=list=>{
  const keys=Object.keys(list[0]);
  const cell=v=>typeof v==='number'?String(+v.toFixed(6)):'"'+String(v??'').replaceAll('"','""')+'"';
  return [keys.join(','),...list.map(r=>keys.map(k=>cell(r[k])).join(','))].join('\n');
};
const sections=[
  '# Five methods against direct Codex',
  '[Matched cases](baseline-cases.csv) · [Summary data](baseline-summary.csv) · [Django study](django/README.md) · [Comparison rule](../decisions.md#benchmark-baseline)',
  'Percentages compare each method with direct Codex on the same cases and settings. Negative means fewer tokens. Every table has its own baseline. The score counts first submissions that passed, except for the two ledger tables where it counts correct decisions and findings.',
  '**Window used** estimates the main agent’s largest reported input in tokens. For several cases we show the median of those inputs and compare it with the Codex median. **Main input** adds up all of the main agent’s calls. **Helpers** counts every other worker, including the handoff writer where used. **Total input** adds main and helpers. Repeated history counts each time. **Compactions** shows main / whole team. Shared helpers count in full for each receiving team.',
  '## Hardest case only',
  'The combined [Django ticket](django/protocol.md) has four defects across form handling and database queries. One submission must repair all four. This is one attempt per method per condition. This ticket also appears in the three-task Django tables below.'
];
for(const condition of ['default','early']){
  const title=condition==='default'?'Default compaction':'Early compaction at 18,500 tokens';
  const hard=django.filter(r=>r.task==='joint'&&r.condition===condition);
  sections.push('### '+title,table(compare(hard)));
}
sections.push('## All three Django tasks',
  'The two individual tickets are reused in the combined test. Their checks are correlated. These numbers cannot establish an accuracy advantage in a new repository.');
const show=(study,condition,title,note)=>{
  const entries=summaries.filter(r=>r.study===study&&r.condition===condition);
  if(entries.length!==5)throw Error('Incomplete comparison for '+study+' '+condition);
  sections.push('### '+title,...(note?[note]:[]),table(entries));
};
show('django','default','Django with default compaction');
show('django','early','Django with early compaction');
sections.push('## Other matched experiments',
  'The earlier harnesses have different prompts, task scopes and file tools. Keep these comparisons separate. Each role name refers to the implementation in that experiment.');
show('ledger','default','Current records under default settings',
  'Only the [last three cohorts](default.md) include all five methods. The extra control with two reports and no method guidance is omitted. The first three cohorts lack Ryan and Dex.');
show('stress','3650','Changing records under the 3,650-token trigger',
  'The [original stress run](benchmark.md#research-scores) used a shorter base prompt and multiple turns. The trigger can hide pre-compression inputs from the usage samples.');
show('rules','3650','Three individual business rules',
  'The [coding tasks](benchmark.md#one-request-to-working-code) used a 3,650-token trigger. We count a task only if every hidden case passed.');
show('tracker','default','Forecast tracker with two builders',
  'The [initial tracker run](benchmark.md#one-request-through-two-parallel-builders) gave every lead two builders. No research scouts ran because of conflicting instructions. The separate scout run has no direct Codex or Ryan arm, so it has no five-way comparison.');
sections.push('## Reproduce the comparison',
  'Run `node workflow/pilot/scorecard.mjs` from the project root. This replays existing evidence offline. It regenerates these tables and both CSVs. The case CSV contains each matched attempt once. Each percentage uses 100 × (method − Codex) / Codex. Comparisons against zero use an absolute difference instead. The summary compares summed inputs and median window readings, never averages of percentage changes.',
  'A complete group requires the same five methods for each case. Missing methods, mixed model versions and mismatched settings cannot form a valid comparison. Failed scored submissions remain in the denominator. [Earlier setup failures](setup-attempts.json) happened before scored submissions and are excluded. The experiments test Research within fixed tasks and interfaces. They do not separately evaluate problem framing or planning.');
save('baseline.md',sections.join('\n\n'));
save('baseline-cases.csv',csv(pairs));
save('baseline-summary.csv',csv(summaries));
console.log('Compared '+pairs.length+' method results across '+pairs.length/5+' matched cases in '+summaries.length/5+' groups.');
