// Standalone local report. Refresh it from the same validated source as the CSVs.
import {writeReport} from './trio.mjs';
import {writeFileSync,renameSync} from 'node:fs';
import {join} from 'node:path';

const root=join(import.meta.dirname,'rerun');
const {by_arm,scorecard,faults}=writeReport(root);
const names={codex:'Plain Codex',pstack:'Native pstack',orchestra_original:'Orchestra · original',orchestra_rerun:'Orchestra · updated'};
const fmt=n=>Number.isFinite(n)?n.toLocaleString('en-US',{maximumFractionDigits:2}):'—';
const percent=(a,b)=>!b||a==null?'—':((a/b-1)*100>0?'+':'')+((a/b-1)*100).toFixed(1)+'%';
const mins=t=>t==null?'—':(t/60000).toFixed(1);
const ratio=(n,d)=>n==null?'—':n+' / '+d;
const rows=by_arm.filter(r=>r.arm==='orchestra_rerun')[0];
const done=rows.graded===rows.planned;
const group=[...new Set(scorecard.map(r=>r.mission))];
const original=by_arm.find(r=>r.arm==='orchestra_original');
const native=by_arm.find(r=>r.arm==='pstack');
const link=(label,path)=>'<a href="'+path+'">'+label+'</a>';
function view(runs,all){
  const largest=Math.max(...runs.map(r=>r.team_tokens||0),1);
  const lines=runs.map(r=>{
    const pass=all?r.graded===r.planned?ratio(r.passes,r.planned):r.graded+' graded':r.outcome;
    const result=all?r.passes===r.planned:r.one_shot_pass;
    const incomplete=all?r.graded!==r.planned:!r.graded;
    const time=all?r.mean_verified_ms:r.verified_ms;
    const cells=[names[r.arm],ratio(r.credited_faults,r.faults_total),fmt(r.team_tokens),fmt(r.uncached_input),
      fmt(r.cached_input),fmt(r.team_output),fmt(r.max_peak),fmt(r.estimated_standard_credits),mins(time),pass];
    return '<tr class="'+r.arm+'">'+cells.map((value,i)=>{
      const cls=i===9?(incomplete?'':result?'pass':'fail'):'';
      const bar=i===2&&r.team_tokens?' style="--bar:'+100*r.team_tokens/largest+'%"':'';
      return '<td class="'+cls+'"'+bar+'>'+value+'</td>';
    }).join('')+'</tr>';
  });
  return '<div class="scroll"><table><thead><tr>'+['Workflow','Caught','Total tokens','Uncached in','Cached in','Output','Peak input','Est. credits',all?'Mean min¹':'Min¹','Pass']
    .map(s=>'<th>'+s+'</th>').join('')+'</tr></thead><tbody>'+lines.join('')+'</tbody></table></div>';
}
function mission(id){
  const selected=scorecard.filter(r=>r.mission===id);
  const previous=selected.find(r=>r.arm==='orchestra_original'),next=selected.find(r=>r.arm==='orchestra_rerun');
  const relevant=faults.filter(f=>f.mission===id);
  const list=(from,to)=>relevant.filter(f=>+f.orchestra_original===from&&f.orchestra_rerun===to).map(f=>f.target).join(', ')||'none';
  const changes=next.graded?'<details><summary>Which faults changed?</summary><p>Newly caught · '+list(0,1)+'</p><p>No longer caught · '+list(1,0)+'</p></details>':'';
  return '<section><h2>'+id+' &nbsp; '+previous.title+' <small>'+percent(next.team_tokens,previous.team_tokens)+' tokens vs original</small></h2>'+view(selected,false)+changes+'</section>';
}
const html=`<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Orchestra · Three matched missions</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f5f6f2;color:#1c3338;font:15px/1.55 system-ui,sans-serif}
main{max-width:1480px;margin:auto;padding:clamp(16px,4vw,58px)}header,small{color:#146a5b;font-weight:650}h1,h2{line-height:1.2;letter-spacing:-.035em}h1{font-size:clamp(28px,4vw,44px);margin:9px 0}h2{font-size:22px;margin:28px 0 12px}small{display:inline-block;font-size:14px;letter-spacing:0;margin-left:12px}
p{max-width:100ch;margin:8px 0 15px;color:#39535b}a,summary{color:#096453;text-underline-offset:3px;cursor:pointer}nav{display:flex;gap:20px;flex-wrap:wrap}
.scroll{overflow-x:auto;background:white;border-radius:10px;border:1px solid #d6dfda}
table{border-collapse:collapse;width:100%;text-align:right;white-space:nowrap;font-size:14px;font-variant-numeric:tabular-nums}th,td{padding:10px 12px;border-bottom:1px solid #e5eae8}th{color:#47615d;font-size:13px;background:#edf1ef}td:first-child,th:first-child{text-align:left;font-weight:600;position:sticky;left:0;background:inherit}tr{background:white}td:nth-child(3){background:linear-gradient(to right,#adc8df 0 var(--bar,0),transparent var(--bar,0) 100%) bottom left / 100% 3px no-repeat}tr.orchestra_rerun{background:#dff4eb;font-weight:650}td.pass{color:#146552}td.fail{color:#a14326}
details,footer{margin-top:12px;font-size:14px}footer{padding-top:12px;border-top:1px solid #cad4d1;margin-top:28px}
</style></head><body><main><header>ORCHESTRA &nbsp; / &nbsp; WORKFLOW COST STUDY &nbsp; · &nbsp; ${rows.graded} of 3 graded</header>
<h1>Three matched missions</h1>
<p>${done?'Updated Orchestra used <b>'+percent(rows.team_tokens,original.team_tokens)+'</b> total tokens versus the original and <b>'+percent(rows.team_tokens,native.team_tokens)+'</b> versus native pstack.':'Only completed runs count. Totals appear when all three grades are available.'} The missions had the largest original token gaps against pstack. Only Orchestra ran again.</p>
<nav>${link('Study notes','README.md')}${link('All rows · CSV','scorecard.csv')}${link('Totals','by_arm.csv')}${link('Differences','deltas.csv')}${link('Faults','faults.csv')}${link('Original study','../../full_stack/results/index.html')}</nav>
<h2>All three missions</h2>${view(by_arm,true)}
<p>“Caught” counts seeded defects detected by submitted tests. Pass also requires a valid delivery and green public and hidden checks. Each count answers a different question.</p>
${group.map(mission).join('')}
<footer><p>¹ Minutes through grading for successful deliveries only. Timing includes waiting. Peak input is the largest single request, estimated for native pstack. Cached input is already included in total tokens. A dash means unavailable or inapplicable.</p>
<p>Codex and Orchestra used GPT-6.3 Astra at medium effort and default compaction. Estimated credits use ${link('Standard Codex rates','https://help.openai.com/en/articles/12642688-chatgpt-rate-card-for-plus-pro-and-business')}. Native pstack used Claude Opus 5.6. Its final report supplies usage. Different providers can tokenize the same text differently. No cross-provider price estimate is made.</p>
<p>One attempt per setup and mission. The originals are historical controls. The previous stock-only trial is excluded. Selecting the largest gaps can make reductions on a repeat appear larger.</p></footer>
</main></body></html>`;
const file=join(root,'index.html'),tmp=file+'.'+process.pid+'.tmp';
writeFileSync(tmp,html);
renameSync(tmp,file);
console.log(rows.graded+' of '+rows.planned+' graded. Saved '+file);
