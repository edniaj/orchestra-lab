"""Create a self-contained window.html beside an audited export. No active run access."""
import argparse
import csv
import json
import math
from pathlib import Path

NAMES = {
    'P01': 'Cold room dispatch', 'P03': 'Tuition invoices', 'P05': 'Overnight shifts',
    'P02': 'Cable cutting bench', 'P04': 'Cooperative settlement', 'P06': 'Shared equipment',
    'M01': 'Nested formulas', 'M02': 'Forecast dispatch', 'M05': 'Catering levy',
    'M06': 'Supplier payments', 'M09': 'Storefront catalogs', 'M10': 'Complaint history',
}
ARMS = {'A': 'Plain Codex', 'B': 'Codex with map', 'C': 'V1 without map'}


def read(folder, name):
    with (folder / (name + '.csv')).open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def num(row, key):
    raw = row.get(key)
    if raw in (None, ''):
        return None
    value = float(raw) if key == 'elapsed_s' else int(raw)
    if value < 0 or not math.isfinite(value):
        raise ValueError(f'Invalid {key}')
    return value


def unique(rows, key):
    index = {row[key]: row for row in rows}
    if len(index) != len(rows):
        raise ValueError(f'Duplicate {key}')
    return index


def collect(folder):
    """Whitelist numeric telemetry and published labels. Never embed paths, logs or source excerpts."""
    rows = unique(read(folder, 'raw_results'), 'slot_id')
    audits = unique(read(folder, 'audit'), 'slot')
    revised = (folder / 'regression_scores.csv').is_file()
    scores = unique(read(folder, 'regression_scores'), 'slot') if revised else {}
    if set(rows) != set(audits) or (revised and set(rows) != set(scores)):
        raise ValueError('Slot coverage differs between export tables')
    if len({a['block'] for a in audits.values()}) > 1:
        raise ValueError('Mixed protocol blocks')
    stages = {key: {} for key in rows}
    events = {key: [] for key in rows}
    for s in read(folder, 'stages'):
        key, n = s['slot'], int(s['stage'])
        if n not in range(1, 5) or n in stages[key]:
            raise ValueError(f'Invalid saved stage for {key}')
        stages[key][n] = dict(n=n, peak=num(s,'lead_peak'), passed=num(s,'hidden_pass'),
                              total=num(s,'hidden_total'), visible=num(s,'visible_checks'))
    for event in read(folder, 'usage_events'):
        key = event['slot_id']
        if event['run_id'] != rows[key]['run_id']:
            raise ValueError(f'Wrong run for {key}')
        events[key].append(event)
    attempts = []
    for key, row in sorted(rows.items()):
        m, arm, phase, repeat = (row[k] for k in ('mission','arm','phase','repeat'))
        a, g = audits[key], scores.get(key, {})
        if (key != f'{m}-{repeat}-{arm}' or phase not in ('pilot','scored')
                or row['block_id'] != a['block'] or a['attempt'] != row['run_id']
                or (g and g['run_id'] != row['run_id'])
                or row['status'] != a['automated_status'] or g.get('corrected_status',row['status']) != row['status']):
            raise ValueError(f'Inconsistent audit for {key}')
        calls, compact = [], []
        for event in sorted(events[key], key=lambda x: int(x['event_no'])):
            if event['worker_id'] != 'lead':
                continue
            if event['event_type'] == 'compaction':
                compact.append(len(calls))
                continue
            if event['event_type'] != 'usage':
                continue
            n = int(event['stage'].removeprefix('request-'))
            tokens, cached, capacity, output, elapsed = (num(event,k) for k in
                ('input_tokens','cached_input_tokens','window_tokens','output_tokens','elapsed_ms'))
            if (n not in stages[key] or capacity == 0 or
                    (tokens is not None and cached is not None and cached > tokens)):
                raise ValueError(f'Invalid usage in {key}')
            calls.append(dict(n=n, tokens=tokens, cached=cached, capacity=capacity, output=output, ms=elapsed))
        peak = num(a,'peak')
        capacity = num(a,'capacity')
        if peak is not None:
            observed = max((c for c in calls if c['tokens'] is not None),
                           key=lambda c: c['tokens'], default=None)
            if observed is None or (observed['tokens'],observed['capacity']) != (peak,capacity):
                raise ValueError(f'Peak mismatch in {key}')
        attempts.append(dict(
            id=key, name=NAMES.get(m,m), mission=m, arm=arm, setup=ARMS[arm],
            group='Pilots' if phase == 'pilot' else f'Scored round {int(repeat)}',
            peak=peak, capacity=capacity, lead=num(row,'lead_input'), helper=num(row,'helper_input'),
            helperCount=num(row,'helpers_launched'), input=num(a,'total_input'), cached=num(row,'cached_input'),
            output=num(a,'output'), seconds=num(row,'elapsed_s'), passed=num(a,'hidden_pass'),
            total=num(a,'hidden_total'), status=row['status'], original=g.get('original_status'),
            detected=num(g,'mutants_detected'), tested=num(g,'mutants_run'), requests=num(a,'requests'),
            calls=calls, compact=compact, stages=[stages[key][k] for k in sorted(stages[key])]))
    return dict(rows=attempts, revised=revised)


HTML = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Lead context by call · Study 1</title>
<style>
*{box-sizing:border-box} :root{--ink:#132e3b;--muted:#526a73;--edge:#dbe3e2;--green:#006961;--soft:#e4f3ee;--line:#008279;--cache:#a3dbcb;--cold:#057969;--amber:#b8581e}
body{margin:0;background:#f4f7f6;color:var(--ink);font:15px/1.45 "Segoe UI",system-ui,sans-serif;font-variant-numeric:tabular-nums}
main{margin:auto;max-width:1280px;padding:28px clamp(14px,4vw,54px) 46px}
h1,h2,h3,p{margin:0}h1{font-size:clamp(27px,3.6vw,39px);letter-spacing:-.04em;font-weight:660;line-height:1.2}
h2{font-size:21px;font-weight:640;letter-spacing:-.024em}h3{font-size:16px;font-weight:630}
button,select{font:inherit;color:inherit;cursor:pointer}button{background:transparent;border:0;padding:0}button:focus-visible,select:focus-visible,[tabindex]:focus-visible{outline:3px solid #3070bc;outline-offset:3px}
header,.row,.head,.legend,nav,.line{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}
header{align-items:flex-end;margin:4px 0 23px}.tag{color:var(--green);text-transform:uppercase;font-size:11px;letter-spacing:.16em;font-weight:750;margin-bottom:7px}
nav{border:1px solid var(--edge);border-radius:10px;padding:4px;gap:3px;background:#fff}
nav button,.modes button{padding:7px 12px;border-radius:7px;font-size:13px;font-weight:620}
nav button[aria-pressed=true]{background:var(--ink);color:white}
.box{background:white;border:1px solid var(--edge);border-radius:15px;box-shadow:0 3px 5px #163a4203;overflow:hidden;margin-bottom:18px}
.pad{padding:20px 24px}.head{border-bottom:1px solid var(--edge);padding:16px 24px}.head p,.caption,.faint,.sub{color:var(--muted);font-size:13px}
select{border:1px solid #b9ceca;border-radius:8px;max-width:100%;background:#fff;padding:8px 10px;font-size:14px;font-weight:600}
.big{font-size:38px;letter-spacing:-.05em;font-weight:650;line-height:1.15;color:var(--green)}
.head .line{justify-content:flex-start}.head .line>div{line-height:1.45}
.chart{display:grid;grid-template-columns:minmax(0,1fr) 228px;gap:22px;padding:20px 24px}
.legend{justify-content:flex-start;font-size:12px;color:var(--muted);gap:14px}
.dot{width:10px;height:10px;border-radius:2px;display:inline-block;margin-right:5px;vertical-align:-1px}
#plot{position:relative;min-width:0}.chart svg{display:block;width:100%;touch-action:pan-y;cursor:crosshair;overflow:visible}
svg text{font:11px "Segoe UI",sans-serif;fill:var(--muted)}svg text.peak{font-weight:700;fill:var(--amber)}
.modes{background:#f1f5f4;padding:3px;border-radius:8px;display:flex}.modes button{padding:5px 9px;font-size:12px}
.modes [aria-pressed=true]{background:white;color:var(--green);box-shadow:0 1px 4px #19443422}
aside{background:#f4f8f7;border:1px solid #dfebe8;border-radius:11px;padding:15px 16px;align-self:stretch}
aside .line,aside .row{gap:4px;font-size:13px;line-height:1.55}
aside .sub{margin:2px 0 12px}aside .row{margin:7px 0}
aside hr{border:0;border-top:1px solid #d7e5e1;margin:10px 0}
aside strong{font-size:24px;letter-spacing:-.02em}
#goto{border-radius:6px;width:100%;font-size:13px;padding:7px 6px;background:#fff;border:1px solid #b6d2cb;color:var(--green);font-weight:620;margin-top:10px}
#goto:hover,.stage:hover{background:var(--soft)}
.meter{height:7px;border-radius:5px;background:#dce5e3;overflow:hidden;margin:7px 0 12px}
.meter span{display:block;height:100%;background:var(--line)}
#stages{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-top:7px}
.stage{text-align:left;border-top:3px solid #cbd9d7;padding:9px;color:var(--ink);border-radius:1px 1px 5px 5px;font-size:12px}
.stage b,.stage span{display:block}.stage[aria-pressed=true]{border-color:var(--green);background:var(--soft)}
.stage span{margin-top:3px;color:var(--muted)}.caption{padding:12px 24px;border-top:1px solid var(--edge)}
#table{overflow-x:auto}table{border-collapse:collapse;font-size:13px;width:100%;white-space:nowrap}
td,th{border-bottom:1px solid #e4eae9;padding:12px 11px;text-align:right}
th{font-size:12px;font-weight:600;color:var(--muted);background:#f8faf9}
th:first-child,td:first-child{text-align:left;padding-left:24px}th:last-child,td:last-child{padding-right:24px}
td:first-child button{font-weight:620;color:var(--green)}tbody tr{cursor:pointer}
tbody tr:hover{background:#f4f9f8}tbody tr.active{background:#eaf5f2;box-shadow:inset 3px 0 var(--green)}
.pass,.fail,.review{display:inline-block;font-size:12px;font-weight:650;border-radius:4px;padding:2px 8px}
.pass{color:#136649;background:#d7efe3}.fail{color:#a53c27;background:#fbe7df}.review{background:#e8edf2}
#metrics{display:flex;flex-wrap:wrap;gap:12px 38px;padding:17px 24px;border-top:1px solid var(--edge)}
#metrics>span{color:var(--muted);font-size:12px}#metrics b{display:block;color:var(--ink);font-size:17px;font-weight:610}
footer{font-size:13px;color:var(--muted)}a{color:var(--green);text-underline-offset:3px}
footer a{margin-left:13px}.links{display:flex;flex-wrap:wrap}
@media(max-width:860px){.chart{grid-template-columns:1fr;gap:12px}.head,.pad,.caption,.chart,#metrics{padding:15px}.head .line{flex-wrap:wrap}#stages{grid-template-columns:repeat(2,1fr)}.big{font-size:32px}aside{display:grid;grid-template-columns:1fr 1fr;gap:0 20px}aside .sub,aside hr{display:none}#goto{grid-column:1/-1}}
@media(max-width:490px){aside{display:block}nav button{padding:6px}.chart .row{gap:7px}.head .line{gap:7px}}
@media print{body{background:white}main{padding:0}.box{break-inside:avoid}button,select{appearance:none}.chart{display:block}aside,#goto,.modes,.links{display:none}table,th{font-size:9px}th,td{padding:6px 4px}#table{overflow:visible}}
</style>
</head>
<body>
<main>
<header>
<div><div class="tag">Study 1 &nbsp; / &nbsp; Experiment 2</div><h1>Lead context by call</h1></div>
<nav id="groups" aria-label="Study phase"></nav>
</header>
<section class="box" aria-label="Individual attempt">
<div class="head">
<div><div class="tag" id="group"></div><select id="attempt" aria-label="Attempt"></select></div>
<div class="line"><span id="high" class="big"></span><div><h3 id="peak"></h3><p id="range"></p></div></div>
</div>
<div class="chart"><div id="plot">
<div class="row">
<div class="legend"><span><i class="dot" style="background:var(--cache)"></i>Cached</span>
<span><i class="dot" style="background:var(--cold)"></i>Uncached</span>
<span><i class="dot" style="background:var(--amber);border-radius:50%"></i>Peak</span></div>
<div class="modes"><button id="full">Full window</button><button id="zoom">Zoom to calls</button></div>
</div>
<svg id="graph" tabindex="0" role="slider" aria-label="Lead call" aria-valuemin="1" aria-describedby="hint"></svg>
<div class="faint" id="hint">Move across the chart or use the arrow keys. Select a request to inspect its peak.</div>
<div id="stages"></div>
</div>
<aside aria-label="Call details"><div id="details" aria-live="polite"></div><button id="goto">Jump to peak</button></aside>
</div>
<div id="metrics"></div>
<p class="caption" id="note"></p>
</section>
<section class="box">
<div class="head"><div><h2 id="heading"></h2><p id="aggregate"></p></div><span class="faint">Select a row to see its calls</span></div>
<div id="table"></div>
<div class="caption">Input includes cached tokens and repeated history. Total tokens add output once.
Hidden checks are from the final submission. Earlier snapshots share checks. Time has zero weight.</div>
</section>
<footer class="row"><span>Automated grades &nbsp;·&nbsp; Evidence review is separate.</span>
<span class="links"><a href="audit.csv">Audit</a><a href="usage_events.csv">Calls</a><a href="stages.csv">Stages</a>
<a href="raw_results.csv">Attempts</a><a id="rules" href="regression_scores.csv">Regression checks</a></span></footer>
</main>
<script id="payload" type="application/json">__DATA__</script>
<script>

'use strict';
const $=id=>document.getElementById(id);
const packet=JSON.parse($('payload').textContent);
const number=x=>x==null?'Unknown':x.toLocaleString('en-US');
const pct=(x,b)=>x==null||!b?'Unknown':(100*x/b).toFixed(2)+'%';
const ratio=(a,b)=>a==null||b==null?'Unknown':number(a)+' / '+number(b);
const secs=t=>t==null?'Unknown':t.toFixed(1)+' s';
const work=r=>r.input==null||r.output==null?null:r.input+r.output;
const knownSum=(list,key)=>list.some(r=>r[key]==null)?null:list.reduce((s,r)=>s+r[key],0);
const mark=(node,flag)=>node.setAttribute('aria-pressed',String(flag));
const escapeText=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const button=(id,fn)=>$(id).addEventListener('click',fn);
const graph=$('graph');
let group, rows, run, selected, peak, zoom=false, firstX, width;
const names=[...new Set(packet.rows.map(r=>r.group))].sort((a,b)=>a.localeCompare(b,'en',{numeric:true}));
$('rules').hidden=!packet.revised;
for(const title of names){
  const tab=document.createElement('button');
  tab.textContent=title;
  tab.addEventListener('click',()=>showGroup(title));
  $('groups').append(tab);
}
function showGroup(name){
  group=name;
  rows=packet.rows.filter(r=>r.group===group);
  for(const tab of $('groups').children)mark(tab,tab.textContent===group);
  $('group').textContent=group+'   /   Selected attempt';
  $('heading').textContent=group==='Pilots'?'Unscored pilot attempts':group+' attempts';
  $('attempt').replaceChildren(...rows.map((r,i)=>new Option(r.mission+' · '+r.name+' · '+r.setup,i)));
  const hasHelpers=rows.some(r=>r.helperCount>0||r.helper>0);
  const total=knownSum(rows,'input'), calls=knownSum(rows,'requests');
  $('aggregate').textContent=rows.length+' attempts   ·   '+number(calls)+' model calls   ·   '+number(total)+' input tokens';
  const labels=['Attempt','Peak input','Window',...(hasHelpers?['Lead input','Helper input']:[]),
    hasHelpers?'Team input':'Input','Cached subset','Output','Total tokens','Time','Hidden','Pass'];
  const body=rows.map((r,i)=>{
    const status=r.status==='pass'?'<span class="pass">Yes</span>':r.status==='fail'?'<span class="fail">No</span>':'<span class="review">Review</span>';
    const label=escapeText(r.mission+' · '+(group==='Pilots'?r.name:r.setup));
    const data=[number(r.peak),pct(r.peak,r.capacity),...(hasHelpers?[number(r.lead),number(r.helper)]:[]),
      number(r.input),number(r.cached),number(r.output),number(work(r)),secs(r.seconds),ratio(r.passed,r.total),status];
    return '<tr data-index="'+i+'"><td><button>'+label+'</button></td><td>'+data.join('</td><td>')+'</td></tr>';
  }).join('');
  $('table').innerHTML='<table aria-label="Attempts in this group"><thead><tr><th>'+labels.join('</th><th>')+
     '</th></tr></thead><tbody>'+body+'</tbody></table>';
  for(const tr of $('table').querySelectorAll('tbody tr')) tr.addEventListener('click',()=>{
    showRun(Number(tr.dataset.index));
    $('group').scrollIntoView({block:'nearest'});
  });
  showRun(0);
}
function highest(n){
  let best=-1;
  run.calls.forEach((c,i)=>{if(c.tokens!=null&&(n==null||n===c.n)&&(best<0||c.tokens>run.calls[best].tokens))best=i;});
  return best;
}
function showRun(i){
  run=rows[i]; peak=run.peak==null?-1:highest(); selected=Math.max(0,peak);
  $('attempt').selectedIndex=i;
  for(const tr of $('table').querySelectorAll('tbody tr')){
    const on=Number(tr.dataset.index)===i;
    tr.classList.toggle('active',on); mark(tr.querySelector('button'),on);
  }
  $('high').textContent=pct(run.peak,run.capacity);
  $('peak').textContent=peak<0?'Peak unavailable':'Peak on call '+number(peak+1)+' of '+number(run.calls.length);
  $('range').textContent=ratio(run.peak,run.capacity)+' input tokens';
  $('goto').disabled=peak<0;
  $('stages').replaceChildren(...run.stages.map(stage=>{
    const b=document.createElement('button');
    b.className='stage';
    b.dataset.n=stage.n;
    b.innerHTML='<b>Request '+stage.n+'</b><span>Peak '+number(stage.peak)+'</span><span>Hidden '+ratio(stage.passed,stage.total)+'</span>';
    const index=highest(stage.n);
    b.disabled=index<0;
    b.addEventListener('click',()=>inspect(index));
    return b;
  }));
  const helpers=run.helperCount>0||run.helper>0;
  const metrics=[['Lead calls',number(run.calls.length)],['Lead input',number(run.lead)],
      ...(helpers?[['Helper input',number(run.helper)],['Team input',number(run.input)]]:[]),
      ['Cached subset',number(run.cached)],['Output',number(run.output)],['Total tokens',number(work(run))],
      ['Elapsed',secs(run.seconds)],['Final hidden checks',ratio(run.passed,run.total)]];
  if(run.tested>0)metrics.push(['Seeded faults detected',ratio(run.detected,run.tested)]);
  $('metrics').innerHTML=metrics.map(([label,value])=>'<span>'+label+'<b>'+value+'</b></span>').join('');
  const notes=['The peak is the largest single lead input divided by the capacity reported for that call.'];
  if(helpers)notes.push('Cached input and output cover the whole team.');
  if(run.original&&run.status!==run.original)notes.push('The earlier regression rule recorded a different result. See the regression checks.');
  if(run.compact.length)notes.push('Lead compactions recorded during this attempt total '+run.compact.length+'.');
  if(run.calls.some(c=>c.tokens==null||!c.capacity))notes.push('Calls without measured input or capacity are blank.');
  if(run.calls.some(c=>c.cached==null))notes.push('Gray bars have no cache measurement.');
  $('note').textContent=notes.join(' ');
  draw();
}
function inspect(i){
  const c=run.calls[i];
  if(!c)return;
  selected=i;
  const fresh=c.tokens==null||c.cached==null?null:c.tokens-c.cached;
  const x=firstX+width*(i+.5)/run.calls.length;
  $('cursor').setAttribute('transform','translate('+x+' 0)');
  graph.setAttribute('aria-valuenow',String(i+1));
  graph.setAttribute('aria-valuetext','Call '+(i+1)+', request '+c.n+', '+number(c.tokens)+' input tokens');
  for(const b of $('stages').children)mark(b,Number(b.dataset.n)===c.n);
  const metric=(title,val)=>'<div class="row"><span>'+title+'</span><b>'+val+'</b></div>';
  const fraction=c.tokens!=null&&c.capacity?Math.min(100,c.tokens/c.capacity*100):0;
  $('details').innerHTML='<div class="line"><h3>Call '+(i+1)+'</h3><b>Request '+c.n+'</b></div>'+
    '<p class="sub">'+(c.ms==null?'Time unknown':secs(c.ms/1000)+' into the attempt')+'</p>'+
    '<strong>'+pct(c.tokens,c.capacity)+'</strong> <span class="faint">of window</span>'+
    '<div class="meter"><span style="width:'+fraction+'%"></span></div>'+
    metric('Input',number(c.tokens))+metric('Cached',number(c.cached))+metric('Uncached',number(fresh))+
    '<hr>'+metric('Output',number(c.output))+metric('Capacity',number(c.capacity));
}
function draw(){
  if(!run)return;
  mark($('full'),!zoom);mark($('zoom'),zoom);
  const w=Math.max(240,Math.round($('plot').clientWidth)),h=268;
  const x0=44,x1=w-10,y0=29,y1=h-36,n=run.calls.length;
  width=x1-x0;firstX=x0;
  graph.setAttribute('viewBox','0 0 '+w+' '+h);
  graph.setAttribute('aria-valuemax',String(Math.max(1,n)));
  if(!n){
    graph.innerHTML='<text x="45" y="110">No lead calls were recorded</text>';
    $('details').textContent='Call details unavailable';
    return;
  }
  const shares=run.calls.map(c=>c.tokens==null||!c.capacity?null:100*c.tokens/c.capacity);
  const max=shares.reduce((m,v)=>Math.max(m,v??0),0);
  const step=max<4?1:max<20?2:max<50?5:10;
  const close=Math.max(step,Math.ceil(max*1.07/step)*step);
  const ceiling=Math.max(100,Math.ceil(max/10)*10);
  const top=zoom?Math.min(ceiling,close):ceiling;
  const dx=width/n,X=i=>x0+dx*(i+.5),Y=v=>y1-(y1-y0)*v/top;
  const line=(a,b,c,d,color,extra='')=>'<line x1="'+a+'" y1="'+b+'" x2="'+c+'" y2="'+d+'" stroke="'+color+'" '+extra+'/>';
  const text=(x,y,s,anchor='start')=>'<text x="'+x+'" y="'+y+'" text-anchor="'+anchor+'">'+s+'</text>';
  let svg='';
  for(let j=0;j<=4;j++){
    let value=j*top/4,y=Y(value);
    svg+=line(x0,y,x1,y,j===0?'#9fb4b2':'#dae6e3');
    svg+=text(x0-7,y+4,value+'%','end');
  }
  let prior=-1,lastLabel=-100,last=null;
  const labels=[];
  run.calls.forEach((c,i)=>{
    const x=x0+dx*i,v=shares[i];
    if(c.n!==prior){
      if(i)svg+=line(x,y0-9,x,y1,'#8caaa5','stroke-dasharray="4 4"');
      if(x-lastLabel>25&&x1-x>14){labels.push(text(x+2,14,'R'+c.n));lastLabel=x;}
      prior=c.n;
    }
    if(v==null){last=null;return;}
    const cache=c.cached==null?null:100*c.cached/c.capacity;
    const bar=(a,b,fill)=>'<rect x="'+x+'" width="'+(dx+.04)+'" y="'+Y(b)+'" height="'+Math.max(0,Y(a)-Y(b))+'" fill="'+fill+'"/>';
    svg+=cache==null?bar(0,v,'#aab9bc'):bar(0,cache,'#a3dbcb')+bar(cache,v,'#057969');
    if(last!=null)svg+=line(X(i-1),Y(last),X(i),Y(v),'#00635d','stroke-width="1.25"');
    last=v;
  });
  svg+=labels.join('');
  for(const i of run.compact)svg+=line(x0+i*dx,y0,x0+i*dx,y1,'#936196','stroke-width="2"');
  const ticks=Math.min(n,Math.max(2,Math.floor(width/74)));
  for(let j=0;j<ticks;j++){
    const i=ticks===1?0:Math.round(j*(n-1)/(ticks-1));
    svg+=text(X(i),y1+16,String(i+1),i===0?'start':i===n-1?'end':'middle');
  }
  svg+=text((x0+x1)/2,h-1,'Lead call','middle');
  svg+='<g id="cursor">'+line(0,y0,0,y1,'#132e3b','stroke-width="1.4" stroke-opacity=".7"')+'</g>';
  if(peak>=0&&shares[peak]!=null){
    svg+='<circle cx="'+X(peak)+'" cy="'+Y(shares[peak])+'" r="5.4" fill="#b8581e" stroke="white" stroke-width="2"/>';
  }
  graph.innerHTML=svg;
  inspect(selected);
}
$('attempt').addEventListener('change',e=>showRun(e.target.selectedIndex));
button('zoom',()=>{zoom=true;draw()});
button('full',()=>{zoom=false;draw()});
button('goto',()=>{if(peak>=0)inspect(peak)});
graph.addEventListener('keydown',e=>{
  const keys={ArrowLeft:selected-1,ArrowDown:selected-1,ArrowRight:selected+1,ArrowUp:selected+1,Home:0,End:run.calls.length-1};
  if(Object.hasOwn(keys,e.key)){e.preventDefault();inspect(Math.max(0,Math.min(run.calls.length-1,keys[e.key])));}
});
function point(e){
  const rect=graph.getBoundingClientRect();
  const px=(e.clientX-rect.left)*graph.viewBox.baseVal.width/rect.width;
  inspect(Math.min(run.calls.length-1,Math.max(0,Math.floor((px-firstX)/width*run.calls.length))));
}
graph.addEventListener('pointermove',point);
graph.addEventListener('pointerdown',point);
window.addEventListener('resize',draw);
showGroup(names[names.length-1]);
</script>
</body>
</html>
'''


def build(folder):
    folder = Path(folder)
    data = collect(folder)
    if not data['rows']:
        raise ValueError('No exported attempts')
    payload = json.dumps(data, separators=(',', ':'), allow_nan=False).replace('<', r'\u003c')
    dest = folder / 'window.html'
    with dest.open('x', encoding='utf-8', newline='\n') as output:
        output.write(HTML.replace('__DATA__', payload))
    return dest


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='Existing audit export directory')
    print(build(parser.parse_args().folder))

