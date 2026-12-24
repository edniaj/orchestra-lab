"""Seven matched setups on three new multi-stage releases."""
import csv
from pathlib import Path
import sys
import json
import functools
import ast

HERE = Path(__file__).resolve().parent
V3 = HERE.parent / 'tryton_v3'
sys.path.insert(0, str(V3))
import harness as h
sys.path[:0] = [str(HERE), str(V3)]
import plan as v3plan
import grade
import missions
from copy import deepcopy

DOMAINS = {'F04': 'stock', 'F05': 'sales', 'F06': 'project'}
NAMES = {'A':'codex','B':'codex','C':'v1','D':'v1_5','R':'ryan','P':'pstack','X':'dex'}
METHODS = {'C':'research/v1.md', 'D':'v1_5/research.md', 'R':'research/ryan.md',
           'P':'research/pstack.md', 'X':'research/dex.md'}
h.case = functools.lru_cache(None)(missions.case)
_original_suite = h.suite

def suite(name, stage, changes, kind):
    if kind == 'regressions':
        files = {k:v for k,v in h.case(name)['starter'].items() if k.startswith('public/')}
        h.need(files and stage==4,'No public support')
        return h.check(name, changes, files, kind, [])
    return _original_suite(name,stage,changes,kind)
h.suite = suite

def schedule():
    rows=[]
    for m, arms in zip(DOMAINS, ('BCDRPXA','RPXABCD','XABCDRP')):
        for a in arms:
            rows.append(dict(slot_id=f'{m}-1-{a}',mission=m,phase='scored',repeat='1',arm=a,
                             method=NAMES[a],added_navigation='app_map_only' if a=='B' else 'none',
                             optional_guides='none',effort='medium',compaction='default',messages='4',
                             baseline=f'{m}-1-A',launch_status='PLANNED'))
    h.need(len(rows)==21 and {(x['arm'],x['mission']) for x in rows}==
           {(a,m) for a in NAMES for m in DOMAINS},'Incomplete set')
    return rows

def participant(name):
    c=h.case(name)
    h.need(len(c['briefs'])==len(c['updates'])==4,'Expected four stages')
    tests=[f['test'] for f in c['facts']]
    h.need(len(tests)==len(set(tests)) and sorted(tests)==h.methods(c['hidden']),'Behavior tests mismatch')
    h.need(len(c['mutants'])==len(c['mutant_tests']) and set(c['mutant_tests'])<=set(tests),'Missing fault')
    known=set(c['starter'])|set(h.sources())
    for n,files in enumerate(c['updates'],1):
        h.need(not known.intersection(files),'Overwritten source')
        known.update(files)
        for f in c['facts']:
            if f['stage']==n:
                h.need(f['source'] in known,'Unreleased rule')
    return deepcopy({k:c[k] for k in ('starter','updates','briefs')})

def mission_sources(name):
    return sorted(str(p.relative_to(HERE).as_posix()) for p in (HERE/name).iterdir()
                  if p.is_file() and p.suffix in ('.py','.txt'))

def version(name,initial=False):
    files = ['study.py','controls_v5.py','judge_v5.py','missions.py','sections.txt',
             '../tryton_v3/grade.py','../tryton_v3/plan.py','../tryton_v3/controls.py',
             '../tryton_v3/harness.py','../tryton_v3/isolated.py','../tryton_v3/bridge.py',
             '../opus/check_driver.py','../opus/runtime.py','../opus/regression_v2.py','../local_check.py']
    files += mission_sources(name) + ['../tryton_v3/transfer.txt', '../tryton_v3/legacy.txt']
    return h.signature(dict(files={f:h.digest((HERE/f).read_bytes()) for f in files},
                            suite=h.signature(h.case(name)),image=h.digest(h.image(name).read_bytes())))

control=v3plan.controls
control.OUT=HERE/'checks'/'validated'
control.version=version
# All three new applications have green compatibility examples on the original source.
_previous_jobs = control.jobs
def jobs(data):
    for k,patch,kind,ok,target in _previous_jobs(data):
        if k == 'starter-visible':
            ok, target = True, None
        yield k,patch,kind,ok,target
control.jobs=jobs

def prepare(validate):
    h.packages()
    h.sources()
    rows=schedule()
    projects={m:participant(n) for m,n in DOMAINS.items()}
    source=['study.py','run.mjs','workspace.mjs','../workflow_v4/quota.mjs','team.mjs','controls_v5.py','judge_v5.py',
            'missions.py','sections.txt','../tryton_v3/workspace.mjs',
            '../tryton_v3/bridge.py','../tryton_v3/plan.py','../tryton_v3/harness.py','../tryton_v3/grade.py',
            '../tryton_v3/isolated.py','../tryton_v3/controls.py','../tryton_v3/catalog.py',
            '../opus/decisions.py','../opus/runtime.py','../opus/check_driver.py','../opus/regression_v2.py',
            '../local_check.py','../../runner/transport.mjs','../../runner/telemetry.mjs']
    source += ['../tryton_v3/transfer.txt', '../tryton_v3/legacy.txt'] + [s for n in DOMAINS.values() for s in mission_sources(n)]
    checks={}
    if validate:
        for m,n in DOMAINS.items():
            checks[m]=control.validate(n)
            receipt=json.loads((HERE/'checks'/('import-'+n+'.json')).read_bytes())
            h.need(receipt['version']==version(n) and receipt['ok'],'Fixture support control failed')
            checks[m+'_import']=h.signature(receipt)
    freeze=dict(version='orchestra-workflow-v5',rows=rows,domains=DOMAINS,
        model='gpt-6.3-astra',cli='codex-cli 0.180.0-alpha.5.1',
        limits={'input':24_000_000,'output':120_000,'wall_ms':7_200_000,'concurrent_helpers':3},
        sources=json.loads(h.catalog.PIN.read_bytes())['catalog_sha256'],
        package=h.digest((h.OPUS/'product.json').read_bytes()),
        runner={f:h.digest((HERE/f).read_bytes()) for f in source},
        fixtures={m:h.signature(h.case(n)) for m,n in DOMAINS.items()},
        participants={m:h.signature(data) for m,data in projects.items()},
        images={m:h.digest(h.image(n).read_bytes()) for m,n in DOMAINS.items()},controls=checks,
        delivery=(HERE.parents[1]/'study_design/delivery.md').read_text(encoding='utf8'),
        map=(V3/'application-map.md').read_text(encoding='utf8'),
        research={k:(HERE.parents[1]/path).read_text(encoding='utf8') for k,path in METHODS.items()})
    return dict(block=h.signature(freeze),freeze=freeze,library=str(h.catalog.INDEX),projects=projects)

if __name__=='__main__':
    if sys.argv[1:] not in (['--synthetic'],['--verified']): raise ValueError('Unknown mode')
    print(json.dumps(prepare(sys.argv[1]=='--verified'),allow_nan=False))
