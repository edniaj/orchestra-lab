"""Build versioned mission inputs. The participant view never contains the controls."""
from functools import lru_cache
from pathlib import Path, PurePosixPath
import ast
import csv
import hashlib
import json
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
DESIGN = HERE.parents[1] / 'study_design'
DOMAINS = {
    'stock': ('P01','M01','M02'),
    'finance': ('P03','M05','M06'),
    'service': ('P05','M09','M10'),
}
MISSIONS = tuple(sorted(sum(DOMAINS.values(), ())))
COMMON = {p.relative_to(HERE/'common').as_posix(): p.read_text(encoding='utf8')
          for p in (HERE/'common').rglob('*.py')}


def fingerprint(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False,separators=(',', ':')).encode()).hexdigest()


def required(ok, msg):
    if not ok:
        raise ValueError(msg)


def safe_name(path):
    return (isinstance(path, str) and len(path)<170 and path.isascii()
            and re.fullmatch(r'(?:[A-Za-z0-9_-]+/)+[A-Za-z0-9_.-]+',path)
            and all(not part.endswith('.') and part not in {'.','..'} and
                    not re.fullmatch(r'(?i)(con|aux|prn|nul|com\d|lpt\d|__pycache__)(?:\..+)?',part)
                    for part in path.split('/')))


def editable(path):
    return (safe_name(path) and re.fullmatch(r'exchange/(?:\w+/)*\w+\.py', path)
            and path.lower() not in COMMON and not path.lower().startswith('exchange/erp/'))


def methods(files):
    for path, text in files.items():
        if not path.endswith('.py'):
            continue
        for c in ast.parse(text,path).body:
            if isinstance(c, ast.ClassDef):
                for method in c.body:
                    if isinstance(method, ast.FunctionDef) and method.name.startswith('test'):
                        yield method.name


def current(case, stage):
    return sorted(f['test'] for f in case['facts'] if f['stage']<=stage<=f.get('until',4))


def validate(case):
    required(len(case['briefs'])==len(case['updates'])==4,'four requests')
    required(all(isinstance(b,str) and b.strip() and len(b)<1600 and
                 not re.search(r'scenario\.md|AGENTS\.md|hidden/|exchange/|test_\w+\.py',b,re.I)
                 for b in case['briefs']),'invalid or leading owner brief')
    sources = {p.casefold():1 for p in COMMON}
    for stage, files in [(1,case['starter']),*enumerate(case['updates'],1)]:
        required(files, 'missing product evidence')
        for path,text in files.items():
            required(safe_name(path) and path.casefold() not in sources, 'path collision '+path)
            required(not re.search(r'(^|/)(?:scenario\.md|agents\.md|hidden|reference|guides|trytond)(?:/|$)',path,re.I),'unexpected path '+path)
            if path.endswith('.py'):
                required(files is case['starter'] and path.startswith(('exchange/','public/')),'new code in evidence')
                compile(text,path,'exec')
            required(isinstance(text,str) and '\x00' not in text,'bad source')
            sources[path.casefold()]=stage
    required(any(p.startswith('public/test_') for p in case['starter']),'no public checks')
    required(all(safe_name(p) and p.startswith('hidden/test_') and p.endswith('.py') for p in case['hidden']),'private path')
    private = list(methods(case['hidden']))
    required(len(set(private))==len(private) and sorted(private)==sorted(f['test'] for f in case['facts']),'unmapped private test')
    required({f['stage'] for f in case['facts']}=={1,2,3,4},'no check for a stage')
    for f in case['facts']:
        s=f['stage']
        required(f['test'].startswith(f'test_{s}_') and s<=f.get('until',4)<=4 and f['rule'].strip(),'fact window')
        required(sources.get(f['source'].casefold(),10)<=s and f['source'] in view(case,s),'source not yet visible: '+f['source'])
    required(case['reference']!=case['alternate'] and case['mutants'],'need two controls and faults')
    for patch in [case['reference'],case['alternate'],*case['mutants'],
                  *case.get('reference_stages',[]),*case.get('alternate_stages',[])]:
        required(patch and all(editable(p) for p in patch),'invalid control overlay')
        for path,text in patch.items():
            compile(text,path,'exec')
    return case


def view(case, stage):
    required(type(stage) is int and 1<=stage<=4,'bad stage')
    files = {**COMMON,**case['starter']}
    for update in case['updates'][:stage]:
        files.update(update)
    return files


@lru_cache(None)
def get(mission):
    required(mission in MISSIONS, 'Unknown mission')
    domain=next(k for k,v in DOMAINS.items() if mission in v)
    pack=runpy.run_path(str(HERE/domain/'pack.py'))
    if domain=='stock':
        data=pack['compile_mission'](pack['PLANTS'][mission])
    elif 'build_one' in pack:
        data=pack['build_one'](mission)
    else:
        data=pack['build']()[mission]
    addenda = {
        'P01': {
            'records/picking.md': 'The three top-level keys are shipment, requests and crates. The crates value is an array of the crate rows above.',
            'terminals/protocol.md': 'Ticket numbers for print-only entries are retired and never allocated to live devices.',
            'council/amendment.md': 'The signature command has no return value. Readers fetch the revised cards separately.'},
        'P03': {
            'operations/june-incident.md': 'The bank assigns keys within one company and account reference. A different reference may reuse the same key.',
            'operations/august-close.md': 'Process changed references in ascending reference order within a company.'},
        'P05': {
            'records/transfer.md': 'One page means the entire batch selected by a single migrate call. Once imported, the @ receipt is an active original. Reviewers can correct it using the normal correction rules.'},
    }
    for name, note in addenda.get(mission,{}).items():
        group=next(x for x in [data['starter'],*data['updates']] if name in x)
        group[name]=group[name].rstrip()+'\n\n'+note+'\n'
    return validate(data)


def participant(case):
    return dict(starter={**COMMON, **case['starter']}, updates=case['updates'], briefs=case['briefs'])


if __name__=='__main__':
    if len(sys.argv)==3 and sys.argv[1]=='--inputs':
        print(json.dumps(participant(get(sys.argv[2]))))
    else:
        for m in sys.argv[1:] or MISSIONS:
            obj=get(m)
            print(m, obj['title'], len(obj['facts']), fingerprint(obj)[:10])
