"""Make masked review copies from completed attempts. Never load a submission as code."""
from pathlib import Path
from secrets import SystemRandom
import json
import re
import sys

import plan


def masked(value):
    # Preserve business records and reported evidence. Omit workflow and setup names.
    text = re.sub(r'(?i)(?:application[- ]|app |repo |repository )map(?:\.md)?|'
                  r'AGENTS\.md|V1 research|\bCodex\b|\bP0[135]-1-[ABC]\b|'
                  r'\bV1\b(?= (?:workflow|approach|procedure|method))', '[masked]', value)
    return re.sub(r'(?i)[a-z]:[\\/][^\n"]*?[\\/](?=(?:exchange|trytond|handoff|django)[\\/])',
                  '[local]/', text)


def review(folder, domain, blind=False):
    def read(name):
        return json.loads((folder / name).read_bytes())

    case = plan.h.case(domain)
    given = plan.participant(domain)
    records = {path: body for step in (given['starter'], *given['updates'])
               for path, body in step.items() if not path.endswith('.py')}
    changes = read('changes.json')
    packet = dict(requests=given['briefs'], records=records,
                  report=masked((folder / 'lead-report.md').read_text(encoding='utf8')),
                  edited_files=[c['path'] for c in changes],
                  tests={c['path']: masked(c['after']) for c in changes if plan.h.is_test(c['path'])})
    if blind:
        return packet
    a = read('evaluation.json')
    reg = a['regression_v2']
    facts = []
    for f in case['facts']:
        observed = [(n, c['status']) for n, snap in enumerate([*a['history'], a['private']], 1)
                    for c in snap['checks'] if c['id'].split('.')[-1] == f['test']]
        facts.append({**f, 'observations': observed})
    # Summaries of observed checks are evidence. Withhold aggregate grade and telemetry.
    checks = {key: {c['id']: c['status'] for c in a[key]['checks']} for key in ('public', 'private')}
    return dict(**packet,
                rules=facts, checks=checks, passing_on_submission=reg['final_ids'],
                starter_assertions=reg['starter_ids'], passing_both_controls=reg['portable_ids'],
                fault_assertions=reg['detected_by_fault'])


def packet(base, out, blind=False):
    keyfile = out.with_name(out.name + '.key.json')
    if keyfile.exists() or out.is_relative_to(base) or out.exists():
        raise ValueError('Use a new location outside the evidence folder')
    items = plan.schedule()
    marker = 'changes.json' if blind else 'result.json'
    if not all((base / row['slot_id'] / marker).is_file() for row in items):
        raise ValueError('Wait for all nine attempts to finish')
    SystemRandom().shuffle(items)
    packets, key = {}, {}
    for row in items:
        folder = base / row['slot_id']
        if blind or (folder / 'evaluation.json').exists():
            label = f'item-{len(key)+1:02}'
            key[label] = row['slot_id']
            packets[label] = review(folder, plan.DOMAINS[row['mission']], blind)
    out.mkdir(parents=True)
    for label, item in packets.items():
        (out / (label + '.json')).write_text(json.dumps(item, indent=2), encoding='utf8')
    keyfile.write_text(json.dumps(key, indent=2), encoding='utf8')
    print(len(packets), 'evaluable submissions to review')


if __name__ == '__main__':
    packet(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), '--blind' in sys.argv[3:])
