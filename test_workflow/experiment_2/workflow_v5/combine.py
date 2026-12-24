"""Join two completed exports, preserving every first attempt and its block ID."""
import csv
from datetime import datetime
import json
from pathlib import Path
from statistics import mean
import sys
import math
import scores
from summarize import MISSIONS, ARMS

ROOT = Path(__file__).resolve().parent
OLD = ROOT.parent/'workflow_v4'
ORIGINAL = {'F01':'Stock','F02':'Sales','F03':'Billing'}
ALL = ORIGINAL | MISSIONS
BLOCKS = {'original':'Original three', 'expansion':'New three'}
sys.path.insert(0, str(ROOT.parents[1]))
import rank


def read_export(base, missions):
    with (base/'results'/'raw_results.csv').open(encoding='utf8',newline='') as f:
        records = list(csv.DictReader(f))
    receipt = json.loads((base/'results'/'receipt.json').read_bytes())
    assert len(records) == receipt['slots'] == 21
    assert {r['slot_id'] for r in records} == {f'{m}-1-{a}' for m in missions for a in ARMS}
    assert {r['block_id'] for r in records} == {receipt['block']}
    assert sum(r['status']=='pass' for r in records) == receipt['automatic_passes']
    return records


def positive(row, key):
    v = int(row[key])
    assert v >= 0
    return v


def point(row):
    assert row['status'] in ('pass','fail') and not row['protocol_deviation']
    assert row['compaction']=='default' and row['effort']=='medium' and row['repeat']=='1'
    assert row['added_navigation'] == ('app_map_only' if row['arm']=='B' else 'none')
    assert row['slot_id']==row['mission']+'-1-'+row['arm']
    def fraction(k,n):
        return row[k]+'/'+row[n] if row.get(n) and int(row[n]) else None
    assert row['submitted']=='True' or row['status']=='fail'
    return dict(state='Pass' if row['status']=='pass' else 'Fail', submit=row['submitted']=='True',
        input_tokens=positive(row,'team_input'),cached_input_tokens=positive(row,'cached_input'),
        output_tokens=positive(row,'team_output'),helpers=positive(row,'helpers_launched'),
        peak=positive(row,'lead_peak')/positive(row,'lead_capacity'),
        seconds=positive(row,'submission_ms')/1000 if row.get('submission_ms') else None,
        visible=fraction('supplied_passes','supplied_count'),
        hidden=fraction('private_passes','private_count'),
        faults=fraction('faults_detected','faults_total'))


def build():
    records = read_export(OLD,ORIGINAL) + read_export(ROOT,MISSIONS)
    assert len({r['block_id'] for r in records}) == 2
    assert len({r['run_id'] for r in records}) == len(records) == 42
    for k in ['model','cli','lead_capacity','messages']:
        assert len({r[k] for r in records})==1, k
    for a in ARMS:
        assert len({(r['method'],r['optional_guides']) for r in records if r['arm']==a}) == 1
    entries = {(r['mission'],r['arm']):point(r) for r in records}
    scopes = dict(all=list(ALL),original=list(ORIGINAL),expansion=list(MISSIONS))
    scopes.update({m:[m] for m in ALL})
    groups = {k:scores.make_group(entries,ms) for k,ms in scopes.items()}
    for key, g in groups.items():
        assert g['final'] and g['shared']==scopes[key]
        independent=[]
        for a in ARMS:
            subset=[r for r in records if r['mission'] in scopes[key] and r['arm']==a]
            independent.append(dict(arm=a,passed=sum(r['status']=='pass' for r in subset),
                n=len(subset),peak=mean(float(r['lead_fraction']) for r in subset),
                input=sum(int(r['team_input']) for r in subset)))
        for row in rank.rank(independent):
            result,=[x for x in g['rows'] if x['arm']==row['arm']]
            assert row['rank']==result['rank'] and row['passed']==result['won']
            assert math.isclose(row['score'] or 0,result['score'] or 0,rel_tol=1e-7)
    for k,b in [('original',OLD),('expansion',ROOT)]:
        with (b/'efficiency.csv').open(encoding='utf8',newline='') as f:
            by_name={r['workflow']:r for r in csv.DictReader(f) if r['scope']=='all'}
        for r in groups[k]['rows']:
            saved=by_name[r['workflow']]
            assert int(saved['rank'])==r['rank']
            assert math.isclose(float(saved['score'] or 0),r['score'] or 0,abs_tol=1e-8)
            assert saved['faults']=='/'.join(str(i) for i in r['faults'])
    scores.save_csv(ROOT/'combined.csv',groups,ALL)
    with (ROOT/'combined_runs.csv').open('w',encoding='utf8',newline='') as f:
        out=csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in records for k in r)))
        out.writeheader()
        out.writerows(records)
    obj=dict(groups=groups,missions=ALL,blocks=BLOCKS,submitted=sum(x['submit'] for x in entries.values()),ended=len(records),
        total=len(records),reports=True,at=datetime.now().astimezone().strftime('%d %b %H:%M %z'))
    page=(ROOT/'scores.template.html').read_text(encoding='utf8')
    page=page.replace('Expansion scores','Six-mission comparison').replace(' / &nbsp; Expansion',' / &nbsp; Both blocks')
    page=page.replace("textContent='Six-mission comparison'", "textContent='Expansion scores'")
    page=page.replace('All 21 attempt details','New attempt details')
    contents=page.replace('__RECORDS__',json.dumps(obj,allow_nan=False).replace('<',r'\u003c'))
    (ROOT/'combined.html').write_text(contents,encoding='utf8')
    for r in sorted(groups['all']['rows'],key=lambda x:x['rank']):
        print(r['workflow'],r['won'],r['score'],r['peak'],r['input'],r['hidden'],r['faults'])


if __name__ == '__main__':
    build()
