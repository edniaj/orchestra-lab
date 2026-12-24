"""Compare every published scoreboard view against the audited record of each attempt."""
from pathlib import Path
import csv
import json
import math
import re
import sys
from statistics import mean

from summarize import ARMS, MISSIONS

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
import rank


def check(folder=HERE):
    with (folder / 'results' / 'raw_results.csv').open(encoding='utf8', newline='') as f:
        records = list(csv.DictReader(f))
    with (folder / 'efficiency.csv').open(encoding='utf8', newline='') as f:
        scores = list(csv.DictReader(f))
    html = (folder / 'scores.html').read_text(encoding='utf8')
    data = json.loads(re.search(r'id="records">([^<]+)', html).group(1))
    assert data['ended'] == len(records) == 21
    assert data['submitted'] == sum(r['submitted']=='True' for r in records)
    assert len(scores) == 28
    assert len({r['slot_id'] for r in records}) == 21
    assert all(r['status'] in ('pass', 'fail') for r in records)
    for scope in ('all', *MISSIONS):
        missions = list(MISSIONS) if scope == 'all' else [scope]
        group = data['groups'][scope]
        assert group['final'] and group['shared'] == missions
        expected = []
        for arm, name in ARMS.items():
            runs = [r for r in records if r['arm'] == arm and r['mission'] in missions]
            assert sorted(r['mission'] for r in runs) == missions
            def total(k):
                return sum(int(r[k]) for r in runs if r.get(k))
            def counts(part,whole):
                return [total(part),total(whole)] if total(whole) else None
            values = dict(peak=mean(int(r['lead_peak']) / int(r['lead_capacity']) for r in runs),
                          input=total('team_input'), team=total('team_input'), output=total('team_output'),
                          helpers=total('helpers_launched'), cached=total('cached_input'),
                          secs=total('submission_ms') / (len(runs) * 1000) if all(r.get('submission_ms') for r in runs) else None,
                          n=len(runs), graded=len(runs), submitted=sum(r['submitted']=='True' for r in runs),
                          won=sum(r['status'] == 'pass' for r in runs),
                          supplied=counts('supplied_passes','supplied_count'),
                          hidden=counts('private_passes','private_count'),
                          faults=counts('faults_detected','faults_total'))
            values.update({r['mission']: int(r['team_input']) for r in runs})
            expected.append(dict(arm=arm, name=name, passed=values['won'], **values))
        for item in rank.rank(expected):
            browser, = [r for r in group['rows'] if r['arm'] == item['arm']]
            row, = [r for r in scores if r['scope'] == scope and r['workflow'] == item['name']]
            assert browser['workflow'] == item['name'] and row['final'] == 'True'
            for k, v in item.items():
                if k in ('name', 'arm', 'passed'):
                    continue
                if isinstance(v, list) or v is None:
                    assert browser[k] == v and row[k] == ('/'.join(map(str, v)) if v else ''), (row, k)
                else:
                    assert math.isclose(float(row[k]), v) and math.isclose(browser[k], v), (row, k, v)
    print('Verified all 28 score rows and four views against 21 audited submissions.')


if __name__ == '__main__':
    check()
