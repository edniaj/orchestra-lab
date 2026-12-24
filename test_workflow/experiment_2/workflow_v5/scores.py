"""Live and final scoring. Only archived observations go into the final charts."""
from datetime import datetime
from pathlib import Path
from statistics import mean
import csv
import json
import os
import sys
import time
from progress import read
from summarize import ARMS, MISSIONS

ROOT = Path(__file__).resolve().parent


def score(rows, final):
    """Experiment 1 efficiency, descriptive until all selected attempts are graded."""
    eligible=[r for r in rows if (not final or r['won']==r['n']) and r['peak'] and r['input']]
    for row in rows:
        row['score']=None
        if row in eligible:
            row['score']=100*(4*min(r['peak'] for r in eligible)/row['peak']+
                              3*min(r['input'] for r in eligible)/row['input'])/7
    priority=lambda r: (r['won'] if final else 0,r['score'] or 0)
    ordered=sorted(rows,key=priority,reverse=True)
    for n,row in enumerate(ordered):
        if n==0 or priority(row)!=priority(ordered[n-1]):rank=n+1
        row['rank']=rank if eligible or final else None


def ratio(rows,key):
    vals=[tuple(map(int,r[key].split('/'))) for r in rows if r.get(key)]
    return [sum(c) for c in zip(*vals)] or None


def make_group(items, missions):
    finished=all(items[m,a].get('state') in ('Pass','Fail') for a in ARMS for m in missions)
    shared=[m for m in missions if finished or all(items[m,a].get('submit') for a in ARMS)]
    rows=[]
    for a,name in ARMS.items():
        visible=[items[m,a] for m in missions]
        comparable=[items[m,a] for m in shared]
        def measure(rows,key,fn=sum):
            if rows and all(r.get(key) is not None for r in rows):return fn(r[key] for r in rows)
        done=[r for r in visible if r['state'] in ('Pass','Fail')]
        rows.append(dict(arm=a,workflow=name,n=len(missions),graded=len(done),
                         won=sum(r['state']=='Pass' for r in done),
                         state=visible[0]['state'] if len(missions)==1 else '',
                         submitted=sum(bool(r.get('submit')) for r in visible),
                         **{m:items[m,a].get('input_tokens') for m in missions},
                         team=measure(visible,'input_tokens'),cached=measure(visible,'cached_input_tokens'),
                         output=measure(visible,'output_tokens'),helpers=measure(visible,'helpers'),
                         peak=measure(comparable,'peak',mean),input=measure(comparable,'input_tokens'),
                         secs=measure(comparable,'seconds',mean),supplied=ratio(visible,'visible'),
                         hidden=ratio(done,'hidden'),faults=ratio(done,'faults')))
    score(rows,finished)
    return dict(rows=rows,final=finished,shared=shared)


def save_csv(path, groups, missions=MISSIONS):
    with path.open('w',encoding='utf8',newline='') as f:
        out=None
        for key,g in groups.items():
            for row in g['rows']:
                item={'scope':key,'final':g['final'],'scored_missions':' '.join(g['shared'])}
                for k in ['rank','workflow','score','peak','input',*missions,'team','cached','output',
                          'helpers','secs','supplied','hidden','faults','state','submitted','graded','won','n']:
                    v=row.get(k)
                    item[k]='/'.join(str(i) for i in v) if isinstance(v,list) else v
                if out is None:
                    out=csv.DictWriter(f,fieldnames=item.keys())
                    out.writeheader()
                out.writerow(item)


def render(base):
    data={(m,a):read(base/f'{m}-1-{a}') for m in MISSIONS for a in ARMS}
    groups={key:make_group(data,list(MISSIONS) if key=='all' else [key])
            for key in ['all',*MISSIONS]}
    submitted=sum(bool(r.get('submit')) for r in data.values())
    ended=sum(bool(r.get('terminal')) for r in data.values())
    obj=dict(groups=groups,missions=MISSIONS,submitted=submitted,ended=ended,total=len(data),
             title='Expansion scores', reports=(ROOT/'results'/'receipt.json').is_file(),
             at=datetime.now().astimezone().strftime('%H:%M:%S %z'))
    page=(ROOT/'scores.template.html').read_text(encoding='utf8')
    contents=page.replace('__RECORDS__',json.dumps(obj,allow_nan=False).replace('<',r'\u003c'))
    html=ROOT/'scores.html'
    temp=html.with_suffix('.tmp')
    temp.write_text(contents,encoding='utf8')
    os.replace(temp,html)
    csv_out=ROOT/'efficiency.csv'
    save_csv(csv_out.with_suffix('.tmp'), groups)
    os.replace(csv_out.with_suffix('.tmp'),csv_out)
    return submitted,ended


if __name__=='__main__':
    last=None
    while True:
        try:
            count=render(Path(sys.argv[1]))
            if last!=count:print(count,flush=True);last=count
            if count[1]==21 or '--watch' not in sys.argv:break
        except (OSError,json.JSONDecodeError):
            if '--watch' not in sys.argv:raise
        time.sleep(15)
