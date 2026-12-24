"""Live, read-only scoreboard. Only aggregate usage and completed grades are displayed."""
from collections import Counter
from datetime import datetime
from pathlib import Path
from statistics import mean
import json
import sys
import time
import os
import html
from summarize import ARMS, MISSIONS

HERE = Path(__file__).resolve().parent
OUT = HERE/'progress.html'


def read(folder):
    file = folder/'events.jsonl'
    if not file.exists():
        return dict(state='Queued')
    events=[json.loads(line) for line in file.read_bytes().splitlines() if line.endswith(b'}')]
    counts=Counter(e['type'] for e in events)
    submit=next((e for e in events if e['type']=='submission'),None)
    usage=[e for e in events if e['type']=='usage']
    peak=max([e['input_tokens']/e['window_tokens'] for e in usage
              if e['worker_id'] in ('lead','lead-research') and e.get('window_tokens') and
              e.get('input_tokens') is not None],default=None)
    result=folder/'result.json'
    state='Grading' if submit else 'Request '+str(counts['release'])
    row=dict(state=state, submit=submit is not None, helpers=counts['assignment'],peak=peak,
             seconds=submit['elapsed_ms']/1000 if submit else None)
    for k in ('input_tokens','output_tokens','cached_input_tokens'):
        row[k]=sum(e[k] for e in usage) if usage and all(e.get(k)!=None for e in usage) else None
    if submit:
        visible=[e for e in events if e['type']=='check_end' and e['worker_id']=='lead'
                 and e.get('revision')==submit.get('revision')]
        if visible:
            tests=json.loads((folder/visible[-1]['path']).read_bytes())['checks']
            examples=[t for t in tests if t['id'].startswith('public.')]
            row.update(visible=f"{sum(t['status']=='pass' for t in examples)}/{len(examples)}")
    if result.exists():
        verdict=json.loads(result.read_bytes())
        status=verdict['status']
        row['state']={'verified':'Pass','infrastructure_failure':'Review'}.get(status,'Fail')
        row['terminal']=True
        if (folder/'evaluation.json').exists():
            a=json.loads((folder/'evaluation.json').read_bytes())
            supplied=[t for t in a['public']['checks'] if t['id'].startswith('public.')]
            if supplied:row['visible']=f"{sum(t['status']=='pass' for t in supplied)}/{len(supplied)}"
            hidden=[t for t in a['private']['checks'] if t['id'].startswith('hidden.')]
            faults=a['regression_v2']['detected_by_fault']
            if hidden:row['hidden']=f"{sum(t['status']=='pass' for t in hidden)}/{len(hidden)}"
            if faults:row['faults']=f"{sum(bool(ts) for ts in faults.values())}/{len(faults)}"
    return row


def number(n): return f'{n:,}' if n!=None else '—'
def pct(n):return f'{n:.2%}' if n!=None else '—'
def seconds(n):return f'{round(n)//60}m {round(n)%60:02d}s' if n!=None else '—'
def badge(value):
    css={'Pass':'pass','Fail':'fail','Review':'fail','Grading':'grade'}.get(value,'working')
    return f'<span class="{css}">{html.escape(value)}</span>'
def table(labels,rows):
    return ('<div class="scroll"><table><thead><tr>'+''.join('<th>'+s+'</th>' for s in labels)+
            '</tr></thead><tbody>'+''.join('<tr>'+''.join(f'<td>{v}</td>' for v in r)+'</tr>' for r in rows)+
            '</tbody></table></div>')


def render(base):
    entries={(m,a):read(base/f'{m}-1-{a}') for m in MISSIONS for a in ARMS}
    submitted=sum(bool(r.get('submit')) for r in entries.values())
    complete=sum(bool(r.get('terminal')) for r in entries.values())
    total=len(entries)
    comparable=[m for m in MISSIONS if complete==total or all(entries[m,a].get('submit') for a in ARMS)]
    page='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Workflow comparison · Live results</title><style>
    *{box-sizing:border-box}body{font:15px/1.5 "Segoe UI",system-ui,sans-serif;background:#10191d;color:#e2f1ed;margin:0}
    main{max-width:1190px;margin:auto;padding:32px 20px 50px}h1,h2{letter-spacing:-.03em;margin:0}h1{font-size:32px}h2{margin-top:32px;font-size:21px}
    header{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px}
    .tag{color:#8ce0c9;font-weight:700;font-size:12px;letter-spacing:.12em;text-transform:uppercase}
    .scroll{overflow-x:auto;border-radius:12px;border:1px solid #355156;background:#17272d;margin-top:14px}
    table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;font-size:14px}
    td,th{padding:11px 14px;text-align:right;white-space:nowrap}td:first-child,th:first-child{position:sticky;left:0;text-align:left;font-weight:650;background:#1d3138}
    th{background:#243c44;color:#d3e9e7;font-weight:600;font-size:13px}tbody tr+tr{border-top:1px solid #2a4248}
    .pass,.grade,.working,.fail{font-weight:600;border-radius:5px;padding:2px 8px;font-size:13px}
    .pass{background:#16493e;color:#95f0c9}.grade{background:#544122;color:#ffd899}.working{color:#b4d4ff;background:#203b5d}
    .fail{background:#642f36;color:#ffced1}p{color:#afc4c6;margin:4px 0;font-size:14px}a{color:#7ce8ce}progress{width:100%;accent-color:#75ddc7;margin-top:11px}
    b{font-size:20px}body{scrollbar-color:#457472 #142329}tr:hover{background:#213b41}
    </style>'''
    if complete<total:page+='<meta http-equiv="refresh" content="30">'
    page+='</head><body><main><header><div><div class="tag">Orchestra · Experiment 2</div><h1>Workflow comparison</h1></div>'
    page+=f'<div><b>{submitted}/{total} submitted &nbsp; {complete}/{total} graded</b><p>Updated {datetime.now().astimezone():%d %b %H:%M:%S %z}</p></div></header>'
    page+=f'<progress value="{complete}" max="{total}"></progress>'
    page+='<p><a href="scores.html">Open sortable scores for all missions →</a> &nbsp; · &nbsp; <a href="efficiency.csv">Download scores CSV</a></p>'
    if (HERE/'results'/'receipt.json').exists():
        page+='<p><a href="results/index.html">Context charts and evidence</a> &nbsp; · &nbsp; <a href="results/raw_results.csv">All 21 results CSV</a></p>'
    page+='<p>'+('Refreshes every 30 seconds while work continues.' if complete<total else 'All attempts finished. Automated results are shown.')+' One Codex model, medium effort and default compaction.</p>'
    page+=table(['Setup',*MISSIONS.values(),'Passes / graded'],[
        [name,*[badge(entries[m,a]['state']) for m in MISSIONS],
         str(sum(entries[m,a]['state']=='Pass' for m in MISSIONS))+' / '+str(sum(bool(entries[m,a].get('terminal')) for m in MISSIONS))]
        for a,name in ARMS.items()])
    if comparable:
        page+='<h2>Matched submissions · '+', '.join(MISSIONS[m] for m in comparable)+'</h2>'
        page+='<p>Final totals include every scheduled mission. Live totals use missions submitted by all teams. Mean peak measures one lead call. Team input includes cache and helpers.</p>'
        stats=[]
        for a,name in ARMS.items():
            r=[entries[m,a] for m in comparable]
            def agg(k,fn=sum):
                return fn(x[k] for x in r) if all(x.get(k)!=None for x in r) else None
            stats.append([name,pct(agg('peak',mean)),number(agg('input_tokens')),number(agg('cached_input_tokens')),
                          number(agg('output_tokens')),number(agg('helpers')),seconds(agg('seconds',mean))])
        page+=table(['Setup','Mean peak','Team input','Cached subset','Output','Helpers','Mean to submit'],stats)
    for m,mname in MISSIONS.items():
        page+='<h2>'+mname+'</h2>'
        rows=[]
        for a,name in ARMS.items():
            x=entries[m,a]
            rows.append([name,pct(x.get('peak')),number(x.get('input_tokens')),number(x.get('output_tokens')),
                         x.get('visible','—'),x.get('hidden','—'),x.get('faults','—'),badge(x['state'])])
        page+=table(['Setup','Peak window','Team input','Output','Supplied','Hidden','Defects caught','Status'],rows)
    page+='<p>Supplied checks exclude team-written tests. The hidden score and defects caught appear after grading. Time has zero weight. A dash means no recorded measurement yet.</p></main></body></html>'
    tmp=OUT.with_suffix('.tmp')
    tmp.write_text(page,encoding='utf8')
    os.replace(tmp,OUT)
    return submitted,complete

if __name__=='__main__':
    last=None
    while True:
        try:
            values=render(Path(sys.argv[1]))
            if last!=values:
                print('Submitted, graded',values,flush=True)
                last=values
            if values[1]==21 or '--watch' not in sys.argv:break
        except (OSError,json.JSONDecodeError) as error:
            if '--watch' not in sys.argv:raise
            print(type(error).__name__,flush=True)
        time.sleep(15)
