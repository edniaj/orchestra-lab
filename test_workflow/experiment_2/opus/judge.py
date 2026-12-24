"""Stage one isolated, offline unittest. Public requests never expose private checks."""
from pathlib import Path
import json
import sys
import tempfile
import time
from functools import lru_cache
import cases
import runtime
from runtime import sandbox

HERE = Path(__file__).resolve().parent
_BOOT = """import sys, os, runpy
os.environ['USERNAME']='exchange'
os.environ['TRYTOND_TZ']='UTC'
sys.path[:0] = [os.getcwd(),sys.argv[1]]
runpy.run_path('check_driver.py',run_name='__main__')
"""


def validated(changes):
    if isinstance(changes,list):
        items = [(entry['path'],entry['after']) for entry in changes]
    else:
        items = list(changes.items())
    found=set()
    for path,text in items:
        if not cases.editable(path) or path.lower() in found or not isinstance(text,str) or '\0' in text:
            raise ValueError('Invalid edit '+str(path))
        found.add(path.lower())
    return dict(items)


def files_for(case, stage, changes, kind):
    if kind not in ('public','private','regressions'):
        raise ValueError('Unknown suite')
    project=cases.view(case,stage)
    patch=validated(changes)
    known={k.lower():k for k in project}
    if any(known.get(k.lower(),k)!=k for k in patch):
        raise ValueError('case conflict')
    project.update(patch)
    if kind=='private':
        project={p:v for p,v in project.items() if not p.startswith('public/') and
                 not (p.startswith('exchange/') and Path(p).name.startswith('test_'))}
        project.update(case['hidden'])
        project['hidden/__init__.py']=''
    else:
        project['public/__init__.py']=''
    return project


@lru_cache(1)
def packages():
    return str(runtime.verify())


def check(case, stage, changes, kind):
    folder_packages=packages()
    start=time.monotonic()
    selected=cases.current(case,stage) if kind=='private' else []
    files=files_for(case,stage,changes,kind)
    files['selection.json']=json.dumps(dict(kind=kind,methods=selected))
    files['check_driver.py']=(HERE/'check_driver.py').read_text(encoding='utf8')
    with sandbox.slot() as (root,sid), tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        for p,data in files.items():
            dst=root/p
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_text(data,encoding='utf8',newline='\n')
        status=sandbox.child(sid,root,_BOOT,[folder_packages],out,err,60)
        out.seek(0); err.seek(0)
        stdout=out.read(2000000).decode('utf8','replace')
        stderr=err.read(12000).decode('utf8','replace')
    lines=[line[17:] for line in stdout.splitlines() if line.startswith('ORCHESTRA_RESULT=')]
    ms=round((time.monotonic()-start)*1000)
    if status!=0 or len(lines)!=1:
        return dict(kind=kind,passed=False,checks=[],duration_ms=ms,
                    log=f'Check process stopped ({status}). '+stderr[-3000:], process_error=True)
    result=json.loads(lines[0])
    actual=[c['id'].split('.')[-1] for c in result['checks']]
    expected=selected if kind=='private' else (
        list(cases.methods({p:v for p,v in files.items() if p.startswith('public/')})) if kind=='public' else [])
    complete=(sorted(actual)==selected if kind=='private' else set(expected)<=set(actual))
    passed=bool(complete and actual and not result['loader_errors'] and result['ok'] and
                len(actual)==result['count'] and all(c['status']=='pass' for c in result['checks']))
    return dict(kind=kind,passed=passed,checks=result['checks'],log=result['log'],
                complete=complete,duration_ms=ms,process_error=False)


def check_packet(request):
    case=cases.get(request['mission'])
    if request['fingerprint']!=cases.fingerprint(case):
        raise ValueError('Case was modified')
    return check(case,request['stage'],request['changes'],request['kind'])


if __name__=='__main__':
    print(json.dumps(check_packet(json.load(sys.stdin))))
