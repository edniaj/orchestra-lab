"""Recompute the guided comparison from the two audited exports, never from display text."""
from pathlib import Path
import csv
import json
from statistics import mean
import math
import re
import sys

import board
from compare import read, rank

ROOT=Path(__file__).resolve().parent


def verify():
    attempts={}
    raw=[]
    for v in ['v4','v5']:
        f=ROOT/v/'results'/'raw_results.csv'
        attempts.update(read(f,True))
        with f.open(encoding='utf8',newline='') as file:
            raw.extend(csv.DictReader(file))
    assert len(attempts)==len(raw)==len({r['run_id'] for r in raw})==42
    assert len({r['block_id'] for r in raw})==2
    assert all(r['root_map_loaded']==str(r['arm']!='A') for r in raw)
    assert len({r['model'] for r in raw})==len({r['cli'] for r in raw})==1
    assert len({r['lead_capacity'] for r in raw})==1
    for r in raw:
        for k in ('team_input','team_output','cached_input','lead_peak','lead_capacity',
                  'helpers_launched','map_calls','supplied_count','supplied_passes',
                  'private_passes','private_count','faults_detected','faults_total'):
            assert r[k] != '', (r['slot_id'],k)
    counter=board.render()
    assert counter==(42,sum(r['submitted']=='True' for r in raw),42)
    with (ROOT/'scores.csv').open(encoding='utf8') as f:summary=list(csv.DictReader(f))
    with (ROOT/'map_access.csv').open(encoding='utf8') as f:visits=list(csv.DictReader(f))
    for r in raw:
        logs,=[v for v in visits if v['slot_id']==r['slot_id']]
        for k in ['map_calls','map_files_opened','map_direct_lead','map_direct_helper','map_search_snippets']:
            assert logs[k]==r[k],(k,logs,r[k])
    assert len(summary)==63
    page=(ROOT/'scores.html').read_text(encoding='utf8')
    data=json.loads(re.search(r'id="records">([^<]+)',page).group(1))
    assert data['ended']==42
    for k,subset in board.VIEWS.items():
        expected=[]
        for arm,label in board.ARMS.items():
            xs=[r for r in attempts.values() if r['mission'] in subset and arm==r['arm']]
            assert len(xs)==len(subset)
            def total(key):
                return sum(int(t[key]) for t in xs if t.get(key) not in ('',None))
            expected.append(dict(arm=arm,workflow=label,n=len(xs),passed=sum(r['status']=='pass' for r in xs),
                peak=mean(float(t['lead_peak'])/float(t['lead_capacity']) for t in xs),
                input=total('team_input'),output=total('team_output'),cached=total('cached_input'),
                helpers=total('helpers_launched'),faults=(total('faults_detected'),total('faults_total')),
                supplied=(total('supplied_passes'),total('supplied_count')),
                hidden=(total('private_passes'),total('private_count')),opens=total('map_calls')))
        for ref in rank(expected):
            item,=[r for r in summary if r['scope']==k and r['workflow']==ref['workflow']]
            visible,=[r for r in data['groups'][k]['rows'] if r['workflow']==ref['workflow']]
            assert item['final']=='True' and data['groups'][k]['final']
            for key in ['score','rank','peak','input','output','helpers','cached']:
                assert (ref[key] is None)==(item[key]=='')==(visible[key] is None), (k,arm,key)
                assert math.isclose(ref[key] or 0,float(item[key] or 0),rel_tol=1e-8)
                assert math.isclose(ref[key] or 0,visible[key] or 0,rel_tol=1e-8)
            assert ref['passed']==int(item['won'])==visible['won']
            for metric in ('faults','hidden','supplied'):
                if ref[metric][1]:
                    assert list(ref[metric])==visible[metric] and item[metric]=='/'.join(map(str,ref[metric]))
                else:assert visible[metric] is None
            assert ref['opens']==visible['map_calls']
            if k=='all':
                print(ref['workflow'],ref['passed'],ref['score'],ref['peak'],ref['input'],ref['faults'],ref['hidden'],ref['opens'])
    with (ROOT/'raw_results.csv').open('w',encoding='utf8',newline='') as f:
        out=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in raw for k in r)))
        out.writeheader()
        out.writerows(raw)
    assert board.render()==counter
    print('Verified 42 attempts, 63 aggregate rows and nine views.')


if __name__=='__main__':
    verify()
