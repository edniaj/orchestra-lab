"""Prove cross-repo behavior with independent clean processes, one overlay per process."""
from pathlib import Path
from concurrent.futures import as_completed, ThreadPoolExecutor
import sys
import json
import harness as h

OUT=h.HERE/'checks'/'validated'


def jobs(data):
    # The sales counter ships with one red reproduction. Keep it red on the
    # starter and require both corrected implementations to pass every check.
    reproducer='test_partial_return' if data['db_modules']==h.MODULES['sales'] else None
    yield 'starter-visible', {}, 'public', not reproducer, reproducer
    yield 'starter', {}, 'private', False, None
    for k in ('reference','alternate'):
        yield k, data[k], 'private', True, None
        yield k+'-visible', data[k], 'public', True, None
    for i, (delta,target) in enumerate(zip(data['mutants'],data['mutant_tests'])):
        yield 'fault-'+str(i), {**data['reference'],**delta}, 'private', False, target
    for i,path in enumerate(data['reference']):
        yield 'omit-'+str(i), {p:t for p,t in data['reference'].items() if p!=path}, 'private', False, path


def version(name,initial=False):
    files=['harness.py','isolated.py','controls.py','bridge.py','catalog.lock.json']
    checksums={p:h.digest((h.HERE/p).read_bytes()) for p in files}
    if initial:
        checksums['controls.py']='d2938cadde7b54145ef303073371c6d2aa25292f5b4b559f51c9f57f25ddbd36'
    return h.signature(dict(suite=h.signature(h.case(name)), files=checksums,
                     dependencies={p:h.digest((h.OPUS/p).read_bytes()) for p in ('runtime.py','check_driver.py','product.json')},
                     image=h.digest(h.image(name).read_bytes())))


def check_one(name, key, edits, kind, ok, target):
    data=h.case(name)
    if key.startswith('fault-'):
        # Explicit target alone is enough to prove sensitivity to each isolated defect.
        result=h.check(name,edits,data['hidden'],kind,[target])
    else:
        result=h.suite(name,4,edits,kind)
    failures=[c['id'].split('.')[-1] for c in result['checks'] if c['status']=='fail']
    errors=[c['id'] for c in result['checks'] if c['status'] not in ('pass','fail')]
    loaded={p.replace('.','/')+'.py' for p in result['loaded']}
    valid=bool(result['complete'] and ok==result['passed'] and (ok or failures))
    if key=='starter-visible' and target:
        valid=valid and failures==[target] and not errors
    if key.startswith('fault-'):
        valid=valid and target in failures and not errors
    if key in ('reference','alternate'):
        valid=valid and loaded==set(edits)
    if key.startswith('omit-') and target in (h.bridge.EXPORT,h.bridge.INGEST,h.bridge.READER):
        valid=valid and 'test_4_desk_delivery' in failures
    record=dict(mission=name,control=key,overlay=h.signature(edits),target=target,valid=valid,
                checks=result['checks'],loaded=sorted(loaded),failures=failures,errors=errors,
                active=result['activated'],ms=result['duration_ms'])
    if not valid:
        print('FAILED',name,key,result['log'][-1150:],flush=True)
    return record


def run(names, workers=6):
    OUT.mkdir(exist_ok=True,parents=True)
    versions={name:version(name) for name in names}
    results={n:{} for n in names}
    work=[]
    for n in names:
        path=OUT/(n+'.json')
        # Reuse only unchanged checks with identical fixture, database, runtime
        # and verified collector version. Re-run all three starter checks.
        prior=OUT.parent/(n+'.json')
        if not path.exists() and prior.exists():
            old=json.loads(prior.read_bytes())
            if old['version']==version(n,initial=True):
                results[n]={k:v for k,v in old['controls'].items() if v['valid'] and k!='starter-visible'}
        if path.exists():
            old=json.loads(path.read_bytes())
            if old['version']==versions[n]:
                results[n]={k:v for k,v in old['controls'].items() if v['valid']}
        for params in jobs(h.case(n)):
            if params[0] not in results[n]:
                work.append((n,*params))
    work.sort(key=lambda x:(0 if x[1] in ('reference','alternate','starter') else
                            1 if 'visible' in x[1] else 2 if 'omit' in x[1] else 3,x[1]))
    with ThreadPoolExecutor(workers) as pool:
        pending={pool.submit(check_one,*args):args[:2] for args in work}
        for task in as_completed(pending):
            name,key=pending[task]
            try:
                results[name][key]=task.result()
            except Exception as e:
                print('STOPPED',name,key,e,flush=True)
                continue
            record={'mission':name,'version':versions[name],'fixture':h.signature(h.case(name)),
                    'facts':h.case(name)['facts'],'controls':results[name]}
            (OUT/(name+'.json')).write_text(json.dumps(record,indent=2,sort_keys=True)+'\n',encoding='utf8')
            print(name,key,results[name][key]['valid'],len(results[name]),flush=True)
    for name in names:
        validate(name)
    print('All controls verified',flush=True)


def validate(name):
    record=json.loads((OUT/(name+'.json')).read_bytes())
    rows=record['controls']
    expected=list(jobs(h.case(name)))
    h.need(record['version']==version(name) and len(rows)==len(expected),'Invalid controls '+name)
    for key,edits,kind,ok,target in expected:
        r=rows[key]
        h.need(r['valid'] and r['target']==target and r['overlay']==h.signature(edits),'Control failed '+name+' '+key)
    return h.signature(record)


if __name__=='__main__':
    run(sys.argv[1:] or list(h.MODULES))
