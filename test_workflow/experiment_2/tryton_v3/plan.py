"""Three missions crossed with three setups. IDs are local to this independent block."""
from copy import deepcopy
from pathlib import Path
import importlib.util
import sys
import json

import harness as h
import decisions

HERE=h.HERE
spec=importlib.util.spec_from_file_location('pilot_controls',HERE/'controls.py')
controls=importlib.util.module_from_spec(spec)
spec.loader.exec_module(controls)
DOMAINS={'P01':'stock','P03':'sales','P05':'project'}
def schedule():
    result=[]
    # Rotate launch order so a different arm is first on each mission.
    for idx,mission in enumerate(DOMAINS):
        for arm in ('ABC','BCA','CAB')[idx]:
            result.append(dict(slot_id=mission+'-1-'+arm,mission=mission,
                phase='scored',repeat='1',arm=arm,method='V1' if arm=='C' else 'Codex',
                added_navigation='app_map_only' if arm=='B' else 'none',optional_guides='none',
                effort='medium',compaction='default',messages='4',baseline=mission+'-1-A',
                launch_status='PLANNED'))
    return result


FIELDS={
    'stock':'Use an assigned stock move after the scanner has honored old commitments. Send lot/number, quantity and state.',
    'sales':'Use a customer return line after its terms are recomputed, with a stable positive line ID. Send quantity, unit_price and base_price.',
    'project':'Use the project work for the selected statement period and team. Send name, cost and amount_to_invoice.'}


def participant(name):
    data=h.case(name)
    payload=deepcopy({key:data[key] for key in ('starter','briefs','updates')})
    payload['updates'][3]['operations/desk-close.md'] += (
        '\nDesk order. '+FIELDS[name]+' Records for handoff have positive IDs. The desk calls '
        'receive with the export result directly. The operator supplies site and revision. '
        'No scheduler or network service is required.\n')
    return payload


def prepare(validate=True):
    h.packages()
    h.sources()
    rows=schedule()
    h.need(len(rows)==9 and {(r['mission'],r['arm']) for r in rows}==
           {(m,a) for m in DOMAINS for a in 'ABC'},'Wrong cohort')
    names=DOMAINS
    projects={m:participant(n) for m,n in names.items()}
    filelist=('plan.py','run.mjs','workspace.mjs','team.mjs','isolated.py','harness.py','bridge.py','controls.py',
              'grade.py','catalog.py','../opus/decisions.py','../opus/runtime.py','../opus/check_driver.py',
              '../opus/regression_v2.py','../local_check.py','../../runner/transport.mjs','../../runner/telemetry.mjs')
    freeze=dict(version='tryton-django-v3',rows=rows,domains=names,
        model='gpt-6.3-astra',cli='codex-cli 0.180.0-alpha.5.1',
        limits={'input':24_000_000,'output':120_000,'wall_ms':7_200_000,'concurrent_helpers':3},
        sources=json.loads(h.catalog.PIN.read_bytes())['catalog_sha256'],
        package=h.digest((h.OPUS/'product.json').read_bytes()),
        runner={f:h.digest((HERE/f).read_bytes()) for f in filelist},
        fixtures={m:h.signature(h.case(n)) for m,n in names.items()},
        participants={m:h.signature(data) for m,data in projects.items()},
        images={m:h.digest(h.image(n).read_bytes()) for m,n in names.items()},
        controls={m:controls.validate(n) for m,n in names.items()} if validate else {},
        delivery=(HERE.parents[1]/'study_design/delivery.md').read_text(encoding='utf8'),
        map=(HERE/'application-map.md').read_text(encoding='utf8'),
        research=(HERE.parents[1]/'research/v1.md').read_text(encoding='utf8'))
    return dict(block=h.signature(freeze),freeze=freeze,library=str(h.catalog.INDEX),projects=projects)


if __name__=='__main__':
    if sys.argv[1:]==['--synthetic']:
        output=prepare(False)
    elif sys.argv[1:]==['--verified']:
        output=prepare()
    else:
        raise ValueError('Choose a preparation mode')
    print(json.dumps(output,allow_nan=False))
