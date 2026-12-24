"""Make offline review copies without setup names, runner grades, model activity or timings."""
from pathlib import Path
from random import Random
import json
import sys
import re

import study_v2 as study
from export_v2 import load


def packet(base, out, phase):
    slots = [base / r['slot_id'] for r in study.schedule()
             if r['repeat'] == phase and (base/r['slot_id']/'evaluation.json').is_file()]
    if not slots:
        raise ValueError('No completed evaluations')
    Random(2407).shuffle(slots)
    out.mkdir(parents=True,exist_ok=False)
    key = {}
    for j, folder in enumerate(slots,1):
        label = f'item-{j:02}'
        key[label] = folder.name
        case = study.mission(folder.name.split('-')[0])
        a = load(folder/'evaluation.json')
        g = a['regression_v2']
        evidence = {p:t for files in (case['starter'], *case['updates']) for p,t in files.items()
                    if not p.endswith('.py')}
        changes = load(folder/'changes.json')
        tests = {c['path']: c['after'] for c in changes if c['path'].startswith('exchange/test_')}
        details = []
        for f in case['facts']:
            observations = []
            for n,part in enumerate([*a['history'],a['private']],1):
                for c in part['checks']:
                    if c['id'].split('.')[-1] == f['test']:
                        observations.append((n,c['status']))
            details.append({**f,'observations':observations})
        report = (folder/'lead-report.md').read_text(encoding='utf8')
        report = re.sub(r'(?i)AGENTS\.md|V1 research|application map|app map|Codex','[masked]',report)
        candidate = dict(requests=case['briefs'],records=evidence,report=report,facts=details,tests=tests,
                         passing_on_submission=g['final_ids'],starter_assertions=g['starter_ids'],
                         passing_both_controls=g['portable_ids'],fault_assertions=g['detected_by_fault'],
                         failures=[p['log'] for p in [a['private'],a['public']] if not p['passed']])
        (out/(label+'.json')).write_text(json.dumps(candidate, indent=2),encoding='utf8')
    out.with_suffix('.key.json').write_text(json.dumps(key,indent=2),encoding='utf8')
    print(len(slots),'review packets')


if __name__=='__main__':
    packet(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3])
