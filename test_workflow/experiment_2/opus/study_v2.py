"""The fixed regression rule and a fresh unscored cohort, in a separate process."""
import json
import runpy
import sys
from functools import lru_cache
from pathlib import Path
from contextlib import ExitStack
from copy import deepcopy
from unittest.mock import patch

import cases
import decisions
import report
import regression_v2
import judge
import prepare
import controls
from runtime import digest

HERE = cases.HERE
NEW = {'P02':'stock_pilot_v2','P04':'finance','P06':'service_pilot_v2'}
original_get = cases.get
original_schedule = decisions.schedule


@lru_cache(None)
def mission(name):
    if name not in NEW:
        if name.startswith('P'):
            raise ValueError('Retired pilot')
        case = deepcopy(original_get(name))
    else:
        module = runpy.run_path(str(HERE/NEW[name]/'pack.py'))
        case = module['build_one'](name)
    if name in ('P04','M05','M06'):
        case['starter']['operations/counter.md'] += (
            '\nR17 desk notice. A waiting delivery whose submitter has lost posting rights '
            'raises PermissionError. Keep the job waiting until those rights are restored.\n')
        case['updates'][2]['operations/recovery.md'] += (
            '\nThe archive stores packed as decoded SQLite TEXT. Original partner tickets never start with @.\n')
    return cases.validate(case)


def schedule():
    rows = []
    for original in original_schedule():
        row = original.copy()
        if row['phase'] == 'pilot':
            old = row['mission']
            new = {'P01':'P02', 'P03':'P04', 'P05':'P06'}[old]
            for key in ('mission','slot_id','baseline'):
                row[key] = row[key].replace(old,new)
        rows.append(row)
    return rows


def verify_control(name, fixture):
    record = json.loads((HERE/'audit/v2'/(name+'.json')).read_bytes())
    files = ('judge.py','runtime.py','check_driver.py','cases.py','controls.py')
    required = {'mission': name, 'fixture': cases.fingerprint(fixture),
                'validated': True, 'common': cases.fingerprint(cases.COMMON),
                'judge': cases.fingerprint({k:(HERE/k).read_text(encoding='utf8') for k in files}),
                'packages': digest((HERE/'product.json').read_bytes())}
    actual = {c['name']:c for c in record['controls']}
    if any(record.get(k)!=v for k,v in required.items()):
        raise ValueError('Control drift '+name)
    for key,stage,edits,kind,expected in controls.plan(fixture):
        item = actual.pop(key)
        if (stage,kind,expected,cases.fingerprint(edits)) != (item['stage'],item['kind'],
                item['expected_pass'],item['overlay_hash']) or bool(item['failed_as_expected']) == expected:
            raise ValueError('Unverified control '+key)
    if actual:
        raise ValueError('Surplus controls')
    return cases.fingerprint(record)


def prepare_all():
    # Use the original checks unchanged, with only the cohort and grader version updated.
    with patch.object(prepare, 'schedule', schedule), patch.object(prepare,'check_control',verify_control):
        pilot = prepare.prepare('pilot')
        scored = prepare.prepare('scored')
    freeze = scored['freeze']
    p = pilot['freeze']
    for key in ('cli','model','limits','runner','sources','package','delivery'):
        if freeze[key] != p[key]:
            raise ValueError('Shared protocol mismatch')
    freeze['rows'] = p['rows'] + freeze['rows']
    for key in ('controls','fixtures'):
        freeze[key].update(p[key])
    freeze['version'] = 'half-v2'
    freeze['grading'] = 'starter assertion or two-control validated seeded fault assertion'
    freeze['cohort'] = list(NEW)
    freeze['attempt_cap_including_original'] = 39
    for f in ('study_v2.py','run_v2.mjs','regression_v2.py','report.py','../local_check.py'):
        freeze['runner'][f] = digest((HERE/f).read_bytes())
    return dict(block=cases.fingerprint(freeze),freeze=freeze,library=pilot['library'],
                projects={**pilot['projects'], **scored['projects']})


def inspect(base, output=None):
    frozen = json.loads((base/'protocol.json').read_bytes())
    block = cases.fingerprint(frozen)
    if prepare_all()['block'] != block:
        raise ValueError('Protocol drift')
    records = report.collect(base)
    for r in records:
        if r['warnings'] or r['block_id'] != block:
            raise ValueError('Incomplete or changed record '+r['slot_id'])
        where = base/r['slot_id']
        if r['runner_status'] in ('verified','did_not_pass'):
            saved = json.loads((where/'evaluation.json').read_bytes())
            g = saved['regression_v2']
            if g['detects'] != (g['starter_detects'] or g['mutant_detects']) or saved['detects'] != g['detects']:
                raise ValueError('Bad verification record')
            passed = saved['public']['passed'] and saved['private']['passed'] and g['detects']
            if passed != (r['status']=='pass'):
                raise ValueError('Bad grade '+r['slot_id'])
    analysis = decisions.analyze(records)
    if output:
        report.export(base,output)
    return {key:analysis[key] for key in ('stage','remaining','issues','pilot','round1','round2')}


def main(args):
    with ExitStack() as stack:
        # Scope the adapter to this process only. The archived runner, schedule and reports stay intact.
        stack.enter_context(patch.object(cases, 'get', mission))
        stack.enter_context(patch.object(decisions, 'schedule', schedule))
        op, *rest = args
        if op=='prepare':
            result=prepare_all()
        elif op=='controls':
            controls.validate(rest,HERE/'audit/v2',6)
            return
        elif op=='check':
            result=judge.check_packet(json.load(sys.stdin.buffer))
        elif op=='regression':
            result=regression_v2.evaluate(json.load(sys.stdin.buffer))
        elif op=='inspect':
            result=inspect(*(Path(x) for x in rest))
        elif op=='input':
            result=cases.participant(mission(*rest))
        else:
            raise ValueError(op)
        print(json.dumps(result,allow_nan=False))


if __name__=='__main__':
    main(sys.argv[1:])
