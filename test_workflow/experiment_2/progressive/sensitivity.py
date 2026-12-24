"""Descriptive check of dependence on one mission. The published scoring rule stays fixed."""
import csv
from pathlib import Path
from statistics import mean
from compare import rank, read, ARMS

ROOT = Path(__file__).resolve().parent


def totals(records):
    points = []
    for arm, name in ARMS.items():
        rows = [r for r in records if r['arm']==arm]
        def total(key):
            return sum(int(r[key]) for r in rows)
        assert len(rows) == len(records)//7 and rows
        points.append(dict(arm=arm, workflow=name, guided=arm!='A', n=len(rows),
                      passed=sum(r['status']=='pass' for r in rows),
                      peak=mean(r['lead_peak']/r['lead_capacity'] for r in rows),
                      peak_tokens=mean(r['lead_peak'] for r in rows), input=total('team_input'),
                      uncached=total('uncached_input'), output=total('team_output'),
                      helpers=total('helpers_launched'), detected=total('faults_detected'),
                      seeded=total('faults_total'), hidden_passed=total('private_passes'),
                      hidden=total('private_count')))
    return rank(points)


def compute(records):
    missions=sorted({r['mission'] for r in records})
    assert len(records)==7*len(missions)
    for m in ['none']+missions:
        sample=[r for r in records if r['mission']!=m]
        scores=totals(sample)
        b=next(r for r in scores if r['arm']=='B')
        for r in scores:
            yield dict(omitted=m, **r,
                       peak_change_vs_B_pct=100*(r['peak']/b['peak']-1),
                       input_change_vs_B_pct=100*(r['input']/b['input']-1),
                       more_detected_vs_B=r['detected']-b['detected'],
                       more_passes_vs_B=r['passed']-b['passed'])


def main():
    records=[r for v in ('v4','v5') for r in read(ROOT/v/'results/raw_results.csv',True).values()]
    results=list(compute(records))
    assert len(results)==49
    with (ROOT/'scores.csv').open(encoding='utf8',newline='') as stream:
        scores=list(csv.DictReader(stream))
    for v in results:
        if v['omitted']=='none':
            row,=[r for r in scores if r['scope']=='all' and r['workflow']==('Codex + guides' if v['arm']=='B' else v['workflow'])]
            assert int(row['rank'])==v['rank'] and int(row['input'])==v['input']
            assert (v['score'] is None)==(row['score']=='')
            assert abs(float(row['score'] or 0)-(v['score'] or 0))<1e-8
        if v['rank']==1:
            print('Omitted',v['omitted'],'rank 1',v['workflow'],v['passed'],'of',v['n'])
    with (ROOT/'sensitivity.csv').open('w',encoding='utf8',newline='') as stream:
        out=csv.DictWriter(stream,fieldnames=list(results[0]))
        out.writeheader()
        out.writerows(results)


if __name__=='__main__':
    main()
