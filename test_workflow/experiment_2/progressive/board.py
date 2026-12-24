"""Read-only live view of all six missions, with separate guide exposure metrics."""
from pathlib import Path
from datetime import datetime
import csv
import sys
import os
import json
import time
import re

ROOT=Path(__file__).resolve().parent
V5=ROOT.parent/'workflow_v5'
sys.path.insert(0,str(V5))
import scores
from progress import read
from summarize import ARMS, MISSIONS as NEW
ARMS['B']='Codex + guides'
OLD={'F01':'Stock','F02':'Sales','F03':'Billing'}
MISSIONS=OLD|NEW
VIEWS={'all':list(MISSIONS),'first':list(OLD),'second':list(NEW)}
VIEWS.update({k:[k] for k in MISSIONS})
FOLDERS={m:Path(os.environ['LOCALAPPDATA'])/'orchestra-2412'/('progressive-v4' if m in OLD else 'progressive-v5') for m in MISSIONS}
PATTERN=re.compile(r'(?:^|/)DIRECTORY(?:-\d+)?\.md$')


def navigation(folder):
    f=folder/'events.jsonl'
    if not f.is_file():
        return {}
    ev=[json.loads(l) for l in f.read_bytes().splitlines() if l.endswith(b'}')]
    opened=[e for e in ev if e['type']=='source' and e['status']=='ok' and
            e['tool']=='read_file' and PATTERN.search(e['path'])]
    paths={e['path'] for e in opened}
    leads=sum(e['worker_id'] in ('lead','lead-research') for e in opened)
    snippets=sum(1 for e in ev if e['type']=='source' and e['status']=='ok'
                 for t in e.get('excerpts',[]) if not t.get('listing') and PATTERN.search(t['path']))
    return dict(map_calls=len(opened),map_files_opened=len(paths),map_direct_lead=leads,
                map_direct_helper=len(opened)-leads,map_search_snippets=snippets)


def write_text(path,content):
    temp=path.with_suffix('.part')
    temp.write_text(content,encoding='utf8')
    os.replace(temp,path)


def render():
    paths={(m,a):FOLDERS[m]/f'{m}-1-{a}' for m in MISSIONS for a in ARMS}
    rows={k:read(p) for k,p in paths.items()}
    nav={k:navigation(p) for k,p in paths.items()}
    groups={k:scores.make_group(rows,v) for k,v in VIEWS.items()}
    for key,group in groups.items():
        for r in group['rows']:
            items=[nav[m,r['arm']] for m in VIEWS[key] if nav[m,r['arm']]]
            for column in ['map_calls','map_direct_lead','map_direct_helper','map_search_snippets']:
                r[column]=sum(t[column] for t in items) if items else None
            r['used']=sum(bool(t['map_calls']) for t in items) if items else None
            r['runs']=len(items)
    submitted=sum(bool(r.get('submit')) for r in rows.values())
    ended=sum(bool(r.get('terminal')) for r in rows.values())
    started=sum(r['state']!='Queued' for r in rows.values())
    ready=all((ROOT/v/'results'/'receipt.json').exists() for v in ('v4','v5'))
    info=dict(groups=groups,missions=MISSIONS,blocks={'first':'First three','second':'New three'},
              submitted=submitted,ended=ended,started=started,total=len(paths),reports=ready,
              paired=(ROOT/'comparison/comparison.md').is_file(),raw=(ROOT/'raw_results.csv').is_file(),
              at=datetime.now().astimezone().strftime('%d %b %H:%M:%S %z'))
    page=(ROOT/'board.template.html').read_text(encoding='utf8')
    write_text(ROOT/'scores.html',page.replace('__RECORDS__',json.dumps(info,allow_nan=False).replace('<',r'\u003c')))
    scores.save_csv(ROOT/'scores.part',groups,MISSIONS)
    os.replace(ROOT/'scores.part',ROOT/'scores.csv')
    with (ROOT/'map_access.part').open('w',encoding='utf8',newline='') as f:
        out=csv.DictWriter(f,fieldnames=['slot_id','workflow','status','map_calls','map_files_opened',
                                        'map_direct_lead','map_direct_helper','map_search_snippets'])
        out.writeheader()
        for (m,a),r in rows.items():
            out.writerow(dict(slot_id=f'{m}-1-{a}',workflow=ARMS[a],status=r['state'],**nav[m,a]))
    os.replace(ROOT/'map_access.part',ROOT/'map_access.csv')
    return started,submitted,ended


if __name__=='__main__':
    last=None
    while True:
        try:
            counts=render()
            if last!=counts:print(counts,flush=True);last=counts
            if counts[2]==42 or '--watch' not in sys.argv:break
        except (OSError,json.JSONDecodeError):
            if '--watch' not in sys.argv:raise
        time.sleep(25)
