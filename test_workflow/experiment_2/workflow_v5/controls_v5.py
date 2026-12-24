"""Offline release gates including public-module availability in regression-only replay."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import sys
import study
from study import h, control, version

def admission(name):
    files=sorted(k for k in h.case(name)['starter'] if k.startswith('public/') and k.endswith('.py'))
    imports='\n'.join('import '+p[:-3].replace('/','.') for p in files)
    probe=imports+'\nimport unittest\nclass Probe(unittest.TestCase):\n    def test_visible_imports(self): self.assertTrue(True)\n'
    result=h.suite(name,4,{'exchange/test_admit.py':probe},'regressions')
    ok=result['passed'] and result['checks']==[{'id':'exchange.test_admit.Probe.test_visible_imports','status':'pass'}]
    h.need(files and ok,'Missing public module or duplicate discovery: '+result['log'][-700:])
    receipt=dict(version=version(name),ok=ok,files=files,checks=result['checks'])
    (study.HERE/'checks'/('import-'+name+'.json')).write_text(json.dumps(receipt,indent=2),encoding='utf8')

if __name__=='__main__':
    names=sys.argv[1:] or list(h.MODULES)
    (study.HERE/'checks').mkdir(exist_ok=True)
    for n in names:study.participant(n)
    with ThreadPoolExecutor(3) as pool:list(pool.map(admission,names))
    print('Public import and discovery controls passed',flush=True)
    control.run(names,workers=8)
