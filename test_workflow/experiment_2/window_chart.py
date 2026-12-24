"""Render an offline calibration chart from the audit bundle and its CSVs."""
from pathlib import Path
from zipfile import ZipFile
import json
import math
import sys
import report


def render(root):
    rows = report.table(root/'raw_results.csv')
    if len(rows)!=4 or any(r['eligible']!='True' or r['cohort']!='calibration' for r in rows):
        raise ValueError('The chart requires all four audited calibration trials.')
    palette=['#48ddbc','#87baff','#fbbd63','#ed91b9']
    series=[]
    with ZipFile(root/'evidence.zip') as z:
        for r in sorted(rows,key=lambda t:(t['effort']!='medium',t['replicate'])):
            key=r['attempt_id']
            events=[json.loads(b) for b in z.read('trials/model-'+r['model']+'/'+key+'/events.jsonl').splitlines()]
            lead={e['worker_id'] for e in events if e['type']=='worker_start' and e['role']=='lead'}
            pts=[]
            step=0
            for e in events:
                if e['type']=='release':step=e['ordinal']
                if e['type']=='usage' and e['worker_id'] in lead and e.get('input_tokens') and e.get('window_tokens'):
                    pts.append([e['elapsed_ms']/60000,e['input_tokens'],e['window_tokens'],step])
            assert max(p[1] for p in pts)==int(r['main_peak_input_tokens'])
            series.append(dict(name=r['effort'].title()+' '+r['replicate'],data=pts,
                peak=float(r['peak_percent']),team=int(r['team_input_tokens']),output=int(r['team_output_tokens']),
                cached=int(r['cached_input_tokens']),passed=int(r['passed'])))
    w,h=1000,410
    end=math.ceil(max(pt[0] for s in series for pt in s['data']))
    height=max(50,math.ceil(max(s['peak'] for s in series)/10)*10)
    x=lambda t:65+905*t/end
    y=lambda p:361-325*p/height
    body=['<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Jetty Supply · Window usage</title>',
    """<style>
    *{box-sizing:border-box}body{margin:0;background:#10161e;color:#f6f7f8;font:16px/1.55 system-ui,sans-serif}
    main{max-width:1110px;margin:auto;padding:4%}small{color:#76dbd3;text-transform:uppercase;letter-spacing:.14em;font-weight:650}
    h1{font-size:clamp(1.7rem,4vw,2.65rem);line-height:1.12;margin:.4em 0}p,footer{color:#b8c8d9;max-width:86ch}
    section{margin:24px 0;background:#161f2a;border:1px solid #324050;border-radius:12px;padding:18px;overflow:auto}
    svg{width:100%;min-width:640px;display:block;font:14px system-ui,sans-serif}text{fill:#aebdce}
    label{cursor:pointer;white-space:nowrap;margin-right:18px;font-size:15px}input{vertical-align:middle}
    path,polyline{fill:none}circle{cursor:crosshair}circle:hover{stroke:white;stroke-width:3px}
    table{width:100%;border-collapse:collapse;font-size:14px;font-variant-numeric:tabular-nums}th,td{padding:12px 8px;text-align:right;border-bottom:1px solid #304052;white-space:nowrap}th{color:#becad8}th:first-child,td:first-child{text-align:left}
    a{color:#8ed7f7}footer{font-size:14px}b{color:#fff}
    </style><main><small>Experiment 2 &nbsp; / &nbsp; Calibration &nbsp; / &nbsp; Jetty Supply</small>""",
    f"<h1>Peak lead context reached {max(s['peak'] for s in series):.1f}%</h1>",
    '<p>Each point is one lead request as a share of its available window. Select a run to hide or show it. Hover over a point for exact tokens and the active task.</p><section>']
    for i,s in enumerate(series):
        body.append(f'<label style="color:{palette[i]}"><input type="checkbox" checked style="accent-color:{palette[i]}" onchange="document.getElementById(\'s{i}\').style.display=this.checked?\'\':\'none\'"> {s["name"]}</label>')
    body.append(f'<svg role="img" aria-label="Lead window percentage by elapsed minutes" viewBox="0 0 {w} {h}">')
    for n in range(0,height+1,10):
        body.append(f'<text x="52" y="{y(n)+5}" text-anchor="end">{n}%</text><path d="M65 {y(n)}H970" stroke="#384557"/>')
    for n,caption in ((40,'40% at least once'),(30,'30% at least five times')):
        body.append(f'<path d="M65 {y(n)}H970" stroke="#e6a268" stroke-dasharray="6 6"/><text x="966" y="{y(n)-9}" text-anchor="end" style="fill:#ffc991">{caption}</text>')
    for n in range(0,end+1,max(1,math.ceil(end/10))):
        body.append(f'<text x="{x(n)}" y="384" text-anchor="middle">{n}m</text>')
    for i,s in enumerate(series):
        ps=s['data']
        color=palette[i]
        coords=' '.join(f'{x(t):.2f},{y(100*v/c):.2f}' for t,v,c,a in ps)
        body.append(f'<g id="s{i}"><polyline points="{coords}" stroke="{color}" stroke-width="2"/>')
        for t,v,c,a in ps:
            task=['Setup','Dispatch','Scanners','Credits','Freight'][a]
            body.append(f'<circle cx="{x(t):.2f}" cy="{y(100*v/c):.2f}" r="2.6" fill="{color}"><title>{s["name"]} · {task} · {t:.2f}m · {v:,} / {c:,} tokens ({v*100/c:.2f}%)</title></circle>')
        body.append('</g>')
    body.append('</svg><table><thead><tr><th>Effort / run</th><th>Lead peak</th><th>Peak tokens</th><th>Team input</th><th>Cached input</th><th>Team output</th><th>Pass</th></tr></thead><tbody>')
    for i,s in enumerate(series):
        body.append(f'<tr><td style="color:{palette[i]}">{s["name"]}</td><td>{s["peak"]:.2f}%</td><td>{max(p[1] for p in s["data"]):,}</td><td>{s["team"]:,}</td><td>{s["cached"]:,}</td><td>{s["output"]:,}</td><td>{"Yes" if s["passed"] else "No"}</td></tr>')
    body.append('</tbody></table></section><footer><b>Why totals can exceed the window.</b> Team input adds every request across leads and helpers. Repeated and cached text counts again. A peak measures the largest individual request. The dashed lines are workload criteria for this study. Pass refers to delivery checks.<p><a href="raw_results.csv">Run data</a> · <a href="stages.csv">Four stages</a> · <a href="checks.csv">All tests</a></p></footer></main></html>')
    (root/'window.html').write_text('\n'.join(body),encoding='utf8')


if __name__=='__main__':
    render(Path(sys.argv[1]))
