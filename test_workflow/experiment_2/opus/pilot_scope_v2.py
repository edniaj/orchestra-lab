"""Static workload sizing and observed per-fact exposure. No model execution."""
import csv
import sys
from pathlib import Path

import study_v2 as study
import cases


def read(path):
    with path.open(encoding='utf8',newline='') as f:
        return list(csv.DictReader(f))


def save(path, rows):
    with path.open('x',encoding='utf8',newline='') as f:
        out = csv.DictWriter(f,fieldnames=rows[0])
        out.writeheader()
        out.writerows(rows)


def summarize(root):
    sizes, traces = [], []
    observations = read(root/'exposures.csv')
    grades = read(root/'checks.csv')
    for name in sorted({r['mission'] for r in study.schedule()}):
        c = study.mission(name)
        files = cases.view(c,4)
        exposed = [r for r in observations if r['slot'].split('-')[0] == name and r['mode']=='read']
        local = {r['path'] for r in exposed if r['path'] in files}
        dep = {r['path'] for r in exposed if r['path'].startswith('trytond/')}
        updates = set().union(*(set(up) for up in c['updates']))
        observed = name in study.NEW
        sizes.append(dict(mission=name,case_files=len(files),case_lines=sum(len(s.splitlines()) for s in files.values()),
                          editable_starter_lines=sum(len(s.splitlines()) for p,s in files.items() if cases.editable(p)),
                          records_released=len(updates),direct_records=len(updates & local) if observed else None,
                          direct_case_files=len(local) if observed else None,direct_tryton_files=len(dep) if observed else None))
        if not observed:
            continue
        slot = name+'-0-A'
        for fact in c['facts']:
            path = fact['source']
            seen = [int(row['stage']) for row in exposed if row['path']==path]
            for n in range(fact['stage'],fact.get('until',4)+1):
                suite = 'history'+str(n) if n<4 else 'private'
                matching = [g['status'] for g in grades if g['slot_id']==slot and g['suite']==suite
                            and g['id'].split('.')[-1]==fact['test']]
                if len(matching)!=1:
                    raise ValueError((slot,n,fact['test']))
                traces.append(dict(slot=slot,stage=n,fact=fact['test'],record=path,
                                  first_direct_stage=min(seen,default=None),read_by_stage=any(s<=n for s in seen),
                                  check=matching[0],behavior=fact['rule']))
    save(root/'case_sizes.csv',sizes)
    save(root/'rule_observations.csv',traces)


if __name__ == '__main__':
    summarize(Path(sys.argv[1]))
