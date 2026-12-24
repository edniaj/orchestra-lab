"""Send each submitted source revision to a fresh, network-isolated grading process."""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor

import harness as h
from plan import DOMAINS
import regression_v2


def run(name,stage,patch,kind):
    try:
        return h.suite(name,stage,patch,kind)
    except RuntimeError as exc:
        message=str(exc).replace('\\','/')
        # Startup errors in edited Python modules are visible to the worker. Infrastructure
        # failures with no patch path retain their separate failure status.
        if 'isolated process 1\n' not in message or not any(
                '/'+key+'"' in message for key in h.edits(patch)):
            raise
        return dict(kind=kind,passed=False,checks=[dict(id='module.startup',status='error')],
                    log=message,complete=False,process_error=False,duration_ms=0)


def regression(name,case,packet):
    tests=h.edits(packet['tests'])
    h.need(all(h.is_test(p) for p in tests),'Only test files for replay')
    modules=tuple(p[:-3].replace('/','.')+'.' for p in tests)
    final={test for test in packet['passedTests'] if test.startswith(modules)}
    starter=packet['starter']
    versions = {v:case[v] for v in ('reference','alternate')}
    versions.update({'fault_'+str(i):{**case['reference'],**delta} for i,delta in enumerate(case['mutants'])})
    def replay(key):
        return key,run(name,4,{**versions[key],**tests},'regressions')
    controls={}
    outcomes={}
    if tests:
        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes=dict(pool.map(replay,versions))
        controls={k:outcomes.pop(k) for k in ('reference','alternate')}
    def ids(result,verdict):
        if not result or not result['complete']:
            return set()
        return regression_v2._ids(result,verdict)
    detected=final & ids(starter,'fail')
    portable=final.copy()
    for control in controls.values():
        portable &= ids(control,'pass')
    by_fault={key:sorted(portable & ids(result,'fail')) for key,result in outcomes.items()}
    found={t for matches in by_fault.values() for t in matches}
    return dict(mission=packet['mission'],fingerprint=packet['fingerprint'],test_fingerprint=h.signature(tests),
                detects=bool(detected or found), starter_detects=bool(detected),mutant_detects=bool(found),
                final_ids=sorted(final),portable_ids=sorted(portable),starter_ids=sorted(detected),
                mutant_ids=sorted(found),detected_by_fault=by_fault,controls=controls,mutants=outcomes)


def grade(packet,op):
    name=DOMAINS[packet['mission']]
    case=h.case(name)
    h.need(h.signature(case)==packet['fingerprint'],'Case drift')
    h.need(h.digest(h.image(name).read_bytes())==packet['image'],'Database drift')
    if op=='regression':
        return regression(name,case,packet)
    h.need(op=='check' and packet['stage'] in (1,2,3,4),'Invalid grading request')
    return run(name,packet['stage'],packet['changes'],packet['kind'])


if __name__=='__main__':
    print(json.dumps(grade(json.load(sys.stdin.buffer),sys.argv[1]),allow_nan=False))
