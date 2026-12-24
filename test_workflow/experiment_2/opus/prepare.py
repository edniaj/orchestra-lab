"""Build the immutable pilot packet. No CLI requests to a model."""
import json
import sys
from pathlib import Path
from runtime import verify, digest, INDEX
import cases
from decisions import schedule

HERE = cases.HERE
MODEL = 'gpt-6.3-astra'
CLI = 'codex-cli 0.180.0-alpha.5.1'
LIMITS = {'input':24_000_000, 'output':120_000, 'wall_ms':7_200_000, 'concurrent_helpers':3}


def check_control(name,fixture):
    c=json.loads((HERE/'audit'/(name+'.json')).read_bytes())
    assert_hash = cases.fingerprint({k:(HERE/k).read_text(encoding='utf8')
                             for k in ('judge.py','runtime.py','check_driver.py','cases.py','controls.py')})
    valid=(c['mission']==name and c['validated'] is True and c['fixture']==cases.fingerprint(fixture)
           and c['common']==cases.fingerprint(cases.COMMON) and c['judge']==assert_hash
           and c['packages']==digest((HERE/'product.json').read_bytes()))
    if not valid:
        raise ValueError('Control drift '+name)
    expected = {'starter_private','starter_public','reference_public','alternate_public'}
    expected.update(f'fault_{i}' for i in range(len(fixture['mutants'])))
    expected.update(f'{k}_stage{s}' for k in ('reference','alternate') for s in range(1,5))
    if {t['name'] for t in c['controls']}!=expected:
        raise ValueError('Incomplete controls '+name)
    return cases.fingerprint(c)


def prepare(phase):
    verify()
    delivery=(cases.DESIGN/'delivery.md').read_text(encoding='utf8')
    research=(HERE.parents[1]/'research/v1.md').read_text(encoding='utf8')
    nav=(HERE/'application-map.md').read_text(encoding='utf8')
    rows=[r for r in schedule() if r['phase']==phase]
    if phase not in ('pilot','scored') or len(rows)!={'pilot':3,'scored':36}[phase]:
        raise ValueError('Invalid manifest')
    if not all(r['effort']=='medium' and r['compaction']=='default' and r['optional_guides']=='none'
               and (r['arm']=='A' if phase=='pilot' else r['arm'] in 'ABC') for r in rows):
        raise ValueError('Unexpected arm')
    names = sorted(set(r['mission'] for r in rows))
    fixtures={m:cases.get(m) for m in names}
    code=['prepare.py','run.mjs','team.mjs','workspace.mjs','cases.py','controls.py','judge.py',
          'runtime.py','check_driver.py','decisions.py','../../runner/telemetry.mjs','../../runner/transport.mjs']
    freeze=dict(rows=rows,model=MODEL,cli=CLI,limits=LIMITS,
                sources=digest(INDEX.read_bytes()),package=digest((HERE/'product.json').read_bytes()),
                runner={f:digest((HERE/f).read_bytes()) for f in code},
                fixtures={m:cases.fingerprint(c) for m,c in fixtures.items()},
                controls={m:check_control(m,c) for m,c in fixtures.items()},
                delivery=delivery,map=nav if phase=='scored' else '',research=research if phase=='scored' else '')
    return dict(freeze=freeze,block=cases.fingerprint(freeze),library=str(INDEX),
                projects={m:cases.participant(c) for m,c in fixtures.items()})


if __name__=='__main__':
    print(json.dumps(prepare(sys.argv[1])))
