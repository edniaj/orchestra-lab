"""Offline acceptance of starter, two correct solutions, staged decisions and seeded faults."""
import argparse
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import cases
import judge
import runtime


def plan(case):
    yield 'starter_public',4,{},'public',True
    yield 'starter_private',4,{},'private',False
    for variant in ('reference','alternate'):
        yield variant+'_public',4,case[variant],'public',True
        for stage in range(1,5):
            versions=case.get(variant+'_stages',[case[variant]]*4)
            if versions[-1]!=case[variant]:
                raise ValueError('Final control inconsistent')
            yield variant+'_stage'+str(stage),stage,versions[stage-1],'private',True
    for i,mutant in enumerate(case['mutants']):
        yield 'fault_'+str(i),4,{**case['reference'],**mutant},'private',False


def one(mission,key,stage,changes,kind,expected):
    case=cases.get(mission)
    result=judge.check(case,stage,changes,kind)
    failures=[c['id'].split('.')[-1] for c in result['checks'] if c['status']=='fail']
    errors=[c for c in result['checks'] if c['status'] not in ('pass','fail')]
    ok=(expected==result['passed'] and result.get('complete') and not errors and
        (expected or failures))
    if key.startswith('fault_') and case.get('mutant_tests'):
        test=case['mutant_tests'][int(key.split('_')[1])]
        ok=ok and test in failures
    if not ok:
        raise ValueError(f'{mission} {key} (wanted {expected}) {errors} '+result['log'][-1800:])
    return dict(name=key,stage=stage,kind=kind,expected_pass=expected,overlay_hash=cases.fingerprint(changes),
                failed_as_expected=failures,checks=result['checks'],duration_ms=result['duration_ms'])


def validate(missions, output, lanes):
    output.mkdir(parents=True,exist_ok=True)
    runtime.verify()
    tasks={}
    records={}
    problems=set()
    for mission in missions:
        case=cases.get(mission)
        records[mission]=dict(mission=mission,title=case['title'],fixture=cases.fingerprint(case),
            common=cases.fingerprint(cases.COMMON), facts=case['facts'], validated=False, controls=[])
    with ThreadPoolExecutor(lanes) as executor:
        for m in missions:
            for item in plan(cases.get(m)):
                tasks[executor.submit(one,m,*item)]=m
        for done in as_completed(tasks):
            mission=tasks[done]
            try:
                row=done.result()
                records[mission]['controls'].append(row)
            except Exception as exc:
                print(str(exc),flush=True)
                problems.add(mission)
            obj=records[mission]
            if len(obj['controls'])==len(list(plan(cases.get(mission)))):
                obj['controls'].sort(key=lambda r:r['name'])
                obj['validated']=True
                obj['packages']=runtime.digest((cases.HERE/'product.json').read_bytes())
                obj['judge']=cases.fingerprint({k:(cases.HERE/k).read_text(encoding='utf8')
                             for k in ('judge.py','runtime.py','check_driver.py','cases.py','controls.py')})
                dest=output/(mission+'.json')
                dest.write_text(json.dumps(obj,sort_keys=True,indent=2)+'\n',encoding='utf8')
                print('Verified',mission,len(obj['facts']),'facts,',len(obj['controls']),'checks of different revisions',flush=True)
    if problems:
        raise SystemExit('Unresolved '+str(sorted(problems)))


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('missions',nargs='+',choices=cases.MISSIONS)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--lanes',type=int,choices=range(1,9),default=5)
    args=parser.parse_args()
    validate(args.missions,args.output,args.lanes)
