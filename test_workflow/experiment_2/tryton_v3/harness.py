"""Verify real module edits in a private, database-backed Tryton check process."""
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from hashlib import shake_128
from pathlib import Path
import ast
import json
import re
import runpy
import subprocess
import sys
import tempfile
import time
import catalog
import bridge

HERE = Path(__file__).resolve().parent
OPUS = HERE.parent/'opus'
sys.path.insert(0,str(OPUS))
import runtime

ROOT = runtime.ROOT
STATE = ROOT/'.benchmarks'/'tryton-v3'
MODULES = {'stock':['stock_lot_sled'], 'sales':['sale_amendment','sale_discount','sale_promotion'],
           'project':['project_invoice']}
digest = runtime.digest
boot = "import os,sys,runpy; sys.path[:0]=[os.getcwd(),sys.argv[1]];runpy.run_path('isolated.py',run_name='__main__')"


def need(value, reason):
    if not value:
        raise ValueError(reason)


def signature(obj):
    return digest(runtime.canonical(obj))


def image(name):
    tag = '-'.join(MODULES[name]).encode('utf8')
    return STATE/(shake_128(tag).hexdigest(20)+'-sqlite.dump')


def stage_database(name):
    STATE.mkdir(parents=True,exist_ok=True)
    path = image(name)
    if not path.exists():
        import os
        args = [sys.executable, '-B', '-c',
                'from trytond.tests.test_tryton import activate_module;activate_module('+repr(MODULES[name])+')']
        env = {k:v for k,v in os.environ.items() if not k.startswith(('TRYTOND_', 'DB_'))}
        env.update(DB_NAME=':memory:', DB_CACHE=str(STATE),TRYTOND_TZ='UTC',TRYTOND_DATABASE__URI='sqlite://')
        subprocess.run(args,env=env,check=True,timeout=240)
    return digest(path.read_bytes())


@lru_cache(1)
def sources():
    b=catalog.INDEX.read_bytes()
    need(digest(b)==json.loads(catalog.PIN.read_bytes())['catalog_sha256'],'Source drift')
    return json.loads(b)


def editable(path):
    return path==bridge.INGEST or (bool(re.fullmatch(r'(?:trytond/(?:modules|model)|django)/(?:[a-zA-Z0-9_]+/)*[a-zA-Z0-9_]+\.py',path))
            and path in sources() and '/tests/' not in path and '/test/' not in path and
            not path.endswith('/__init__.py') and not Path(path).name.startswith('test_'))


def is_test(path):
    return bool(re.fullmatch(r'exchange/test_[a-zA-Z0-9_]+\.py',path))


def original(path):
    return bridge.START if path==bridge.INGEST else sources().get(path)


def edits(items):
    if isinstance(items,dict):
        items = [{'path':k,'before':original(k),'after':v} for k,v in items.items()]
    result={}
    seen=set()
    for item in items:
        p=item['path']
        need((is_test(p) or editable(p)) and item['before']==original(p) and
             p.casefold() not in seen and len(p)<170, 'Unexpected edit '+str(p))
        need(isinstance(item['after'],str) and '\0' not in item['after'],'Invalid content')
        result[p]=item['after']
        seen.add(p.casefold())
    return result


@lru_cache(1)
def packages():
    return runtime.verify()


def methods(files):
    return sorted(fn.name for txt in files.values() for obj in ast.parse(txt).body
                  if isinstance(obj,ast.ClassDef) for fn in obj.body
                  if isinstance(fn,ast.FunctionDef) and fn.name.startswith('test_'))


def current(data, stage):
    return sorted(f['test'] for f in data['facts'] if f['stage']<=stage<=f.get('until',4))


@lru_cache(None)
def case(name):
    spec=runpy.run_path(str(HERE/name/'pack.py'))['build'](sources())
    data=bridge.combine(name,spec,sources())
    need(MODULES[name]==data['db_modules'],'Module set drift')
    need(len(data['briefs'])==len(data['updates'])==4 and all(data['updates']),'Missing stage')
    need(all(b.strip() and not re.search(r'AGENTS\.md|scenario\.md|hidden/|test_\w+\.py',b,re.I)
             for b in data['briefs']),'Prompt leak')
    known=set(data['starter'])|set(sources())
    for n,files in enumerate(data['updates'],1):
        need(not (known & files.keys()),'Replaced previous source')
        known.update(files)
        for f in data['facts']:
            if f['stage']==n:
                need(f['source'] in known and f['rule'].strip(),'Decision without evidence '+f['test'])
    ids=[f['test'] for f in data['facts']]
    need(sorted(ids)==methods(data['hidden']) and len(ids)==len(set(ids)),'Test index mismatch')
    need(set(current(data,4))==set(ids),'Unexpected superseded rule')
    need(len(data['mutant_tests'])==len(data['mutants']) and
         set(data['mutant_tests'])<=set(ids),'Unmapped defects')
    need(data['reference']!=data['alternate'],'Duplicate controls')
    for version in ('reference','alternate'):
        patch=edits(data[version])
        need(all(original(k)!=v for k,v in patch.items()),'Empty changes')
        need(len({k.split('/')[2] for k in patch if k.startswith('trytond/modules/')})>=2,
             'Insufficient application breadth')
        need(set((bridge.EXPORT,bridge.INGEST,bridge.READER))<=set(patch),'Incomplete integration')
    return data


def suite(name,stage,changes,kind):
    data=case(name)
    if kind=='private':
        return check(name,changes,data['hidden'],kind,current(data,stage))
    need(kind in ('public','regressions'),'Unknown suite')
    files={k:v for k,v in data['starter'].items() if k.startswith('public/')} if kind=='public' else {}
    return check(name,changes,files,kind,methods(files))


def check(name, patch, files, kind, methods):
    """All Python code from the participant runs only in the locked native test slot."""
    started=time.monotonic()
    patch=edits(patch)
    tree={k:v for k,v in patch.items() if editable(k)}
    cfg={'edits':sorted(tree),'db_modules':MODULES[name]}
    tree['handoff/__init__.py']=''
    tree['handoff/models.py']=bridge.MODEL
    tree.setdefault(bridge.INGEST,bridge.START)
    if kind!='private':
        tree.update({k:v for k,v in patch.items() if is_test(k)})
    tree['exchange/__init__.py']=''
    ns='hidden' if kind=='private' else 'public'
    tree[ns+'/__init__.py']=''
    for k,v in files.items():
        need(re.fullmatch(ns+r'/test_\w+\.py',k),'Bad check path '+k)
        tree[k]=v
    tree.update({'selection.json':json.dumps(dict(kind=kind,methods=methods)),
                 'check_driver.py':(OPUS/'check_driver.py').read_text(encoding='utf8'),
                 'isolated.py':(HERE/'isolated.py').read_text(encoding='utf8'),
                 'run.json':json.dumps(cfg)})
    db=image(name)
    with runtime.sandbox.slot() as (folder,sid),tempfile.TemporaryFile() as out,tempfile.TemporaryFile() as err:
        (folder/db.name).write_bytes(db.read_bytes())
        for key,data in tree.items():
            dest=folder/key
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_text(data, encoding='utf8', newline='\n')
        code=runtime.sandbox.child(sid,folder,boot,[str(packages())],out,err,120)
        out.seek(0)
        lines=out.read(2_000_000).decode('utf8','replace').splitlines()
        err.seek(0)
        stderr=err.read().decode('utf8','replace')[-2500:]
    def info(prefix):
        return [json.loads(line[len(prefix):]) for line in lines if line.startswith(prefix)]
    receipts,results=info('MODULES='),info('ORCHESTRA_RESULT=')
    if code!=0 or len(results)!=1 or len(receipts)!=1:
        raise RuntimeError(f'{name} isolated process {code}\n'+stderr)
    data=results[0]
    selected=[x['id'].split('.')[-1] for x in data['checks']]
    complete=(sorted(selected)==sorted(methods) if kind=='private' else set(methods)<=set(selected))
    ok=bool(complete and selected and data['ok'] and len(selected)==data['count']
            and not data['loader_errors'] and all(x['status']=='pass' for x in data['checks']))
    return dict(kind=kind,passed=ok,checks=data['checks'],log=data['log'],complete=complete,
                process_error=False,duration_ms=round((time.monotonic()-started)*1000),**receipts[0])


def smoke(name):
    probe = '''import unittest
from trytond.pool import Pool
from trytond.tests.test_tryton import with_transaction
class Probe(unittest.TestCase):
    @with_transaction()
    def test_pool(self):
        self.assertTrue(Pool().get('ir.module').search([('state','=','activated')]))
'''
    result=check(name,{}, {'public/test_probe.py':probe},'public',['test_pool'])
    need(result['passed'],result['log'])
    print(name,len(result['activated']),'activated modules',result['duration_ms'],'ms')


if __name__=='__main__':
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(smoke,MODULES))
