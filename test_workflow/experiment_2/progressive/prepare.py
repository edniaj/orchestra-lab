"""Build a fresh, isolated navigation overlay without changing original grades or projects."""
from pathlib import Path
import sys
import json
import os
import csv
from functools import lru_cache

HERE = Path(__file__).resolve().parent
FIXED = ['prepare.py','run.mjs','team.mjs','workspace.mjs','maps.py','root-map.md']
APP = {
    'handoff/DIRECTORY.md': """# handoff/

- [models.py](models.py) defines the application's persistent records.
- [intake.py](intake.py) handles incoming data.
- [__init__.py](__init__.py) marks this Python package.
""",
    'public/DIRECTORY.md': """# public/

The existing test modules in this directory cover application behavior. Search for the prefix public/ to list the files in this checkout. Project-owned additions go under exchange/.
"""
}
ORIGINAL = {'v4':'08b77f6197d595ab6a50861bc11215518b293044f28e1ed123cddee56bbb9a4e',
            'v5':'5ef5193c0085c3266e56c483452d13fbe74d338719910578b9f6af46a2c54188'}

@lru_cache(None)
def study_for(version):
    if version not in ORIGINAL:
        raise ValueError('Expected v4 or v5')
    sys.path.insert(0,str(HERE.parent/('workflow_'+version)))
    import study
    study.h.need(study.HERE.name=='workflow_'+version,'Use a separate process for each cohort')
    return study


def build_guide_package(study,write=False):
    import maps
    h=study.h
    sources=h.sources()
    local=maps.generate(sources)
    h.need(bool(local) and not (sources.keys() & local.keys()),'Guide collision')
    h.need(all(k.endswith('.md') and len(k)<170 and k.split('/')[0] in ('trytond','django','django_checkout')
               and '..' not in k and not any(c in k for c in '\\:\0') and v.strip() for k,v in local.items()),
           'Invalid package guide')
    h.need(not (APP.keys() & local.keys()),'Unexpected application guide')
    directories=set()
    for name in sources:
        for parent in Path(name).parents:
            if parent!=Path('.'): directories.add(parent.as_posix())
    missing={d for d in directories if d+'/DIRECTORY.md' not in local}
    h.need(not missing, 'Unindexed directory '+str(sorted(missing)[:3]))
    root=(HERE/'root-map.md').read_text(encoding='utf8')
    docs={'AGENTS.md':root,**APP,**local}
    h.need(len(set(p.lower() for p in docs))==len(docs),'Guide path case conflict')
    folder=HERE/'repo'
    for rel,text in docs.items():
        p=folder/rel
        h.need(p.resolve().is_relative_to(folder.resolve()),'Outside overlay')
        if write and not p.exists():
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('x',encoding='utf8',newline='\n') as f:f.write(text)
        h.need(p.read_bytes()==text.encode('utf8'),'Stale guide '+rel)
    h.need({p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}==set(docs),
           'Unexpected extra overlay file')
    meta=dict(package=h.signature(docs),directories=len(directories),guide_count=len(local)+len(APP),
              source_files=len(sources),app_locations=sorted(APP),navigation='root plus on-demand directory maps')
    return root,local,meta


def assemble(version,write=False):
    study=study_for(version)
    h=study.h
    plan=study.prepare(True)
    frozen=plan['freeze']
    h.need(plan['block']==ORIGINAL[version],'Original protocol drift')
    evidence=Path(os.environ['LOCALAPPDATA'])/'orchestra-2412'/('workflow-'+version)
    h.need(json.loads((evidence/'protocol.json').read_bytes())==frozen,'Mismatched original execution')
    root,local,meta=build_guide_package(study,write)
    frozen['parent_protocol']=plan['block']
    frozen['version']='progressive-'+version
    frozen['guidance']=meta
    frozen['guided_runner']={k:h.digest((HERE/k).read_bytes()) for k in FIXED}
    frozen['map']=root
    for r in frozen['rows']:
        if r['arm']!='A':
            r.update(added_navigation='progressive_root',optional_guides='directory_maps')
    schedule=HERE/version/'schedule.csv'
    if write and not schedule.exists():
        with schedule.open('x',encoding='utf8',newline='') as f:
            out=csv.DictWriter(f,fieldnames=list(frozen['rows'][0]))
            out.writeheader()
            out.writerows(frozen['rows'])
    with schedule.open(encoding='utf8',newline='') as f:
        h.need(list(csv.DictReader(f))==frozen['rows'],'Schedule changed')
    plan['block']=h.signature(frozen)
    plan.update(guides=local,appGuides=APP)
    return plan


if __name__=='__main__':
    ver,mode=sys.argv[1:]
    if mode not in ('--build','--verified'):raise ValueError('Unknown mode')
    plan=assemble(ver,mode=='--build')
    print(json.dumps({'block':plan['block'],**plan['freeze']['guidance']} if mode=='--build' else plan,
                     allow_nan=False))
