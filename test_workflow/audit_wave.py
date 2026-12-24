"""Compare submitted work to the same calibrated checks, separate from authored tests."""
import argparse
import csv
from collections import Counter
import hashlib
import json
from pathlib import Path


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def checks(grade, stage):
    return next((p['checks'] for p in grade['phases'] if p['phase'] == stage), [])


def audit(launch, controls, seen):
    summary = load(launch / 'summary.json')
    manifest = load(launch / 'manifest.json')
    key = summary['attempt_id']
    case = controls / summary['mission']
    ref = load(case / 'reference/result.json')
    report = {'attempt_id': key, 'run_id': launch.name, 'status': summary['status']}
    flags = []
    if manifest['hashes'] != load(case / 'controls.json')['hashes']:
        flags.append('fingerprint')
    if summary['protocol_deviation']:
        flags.append(summary['protocol_deviation'])
    if manifest['inputs']['delivery'] != manifest['hashes']['delivery']:
        flags.append('delivery_brief')
    workers = {}
    with (launch / 'events.jsonl').open(encoding='utf-8') as events:
        for line in events:
            event = json.loads(line)
            if event['type'] == 'input':
                packet = (launch / event['file']).read_bytes()
                if event['packet_hash'] != hashlib.sha256(packet).hexdigest():
                    flags.append('input_packet')
                workers[event['worker_id']] = False
            elif event['type'] == 'isolation':
                token = event['thread_id_hash']
                if token in seen or not (event['parentless'] and event['ephemeral']
                                         and event['isolated_dynamic_tools']) or any((
                        event['inherited_instruction_count'], event['environment_count'],
                        event['network_access'])):
                    flags.append('isolation')
                seen.add(token)
                workers[event['worker_id']] = True
    if not workers or not all(workers.values()):
        flags.append('worker_audit')
    report['threads'] = len(workers)
    submitted = launch / 'evaluation/result.json'
    if submitted.exists():
        g = load(submitted)
        for field in ['fixture','hidden','driver','image','pin','reporter']:
            if ref[field] != g[field]:
                flags.append(field)
        if g['submission'].get('tests.py') != ref['fixture']['pilotapp/tests.py']:
            flags.append('public_test_hash')
        for phase in ['public','hidden']:
            expected = [c['check_id'] for c in checks(ref, phase)]
            by_id = {k: [] for k in expected}
            authored = []
            for check in checks(g, phase):
                k = check['check_id'].split(' ', 1)[0]
                if k in by_id:
                    by_id[k].append(check['check_status'])
                elif phase == 'public':
                    authored.append(check)
                else:
                    flags.append('unrecognized_hidden_check')
            report[phase+'_required'] = len(expected)
            report[phase+'_passed'] = sum(v == ['pass'] for v in by_id.values())
            report[phase+'_missing'] = sum(not v for v in by_id.values())
            if any(not v for v in by_id.values()):
                flags.append(phase+'_missing')
            if phase == 'public':
                report['extra_public_passes'] = sum(c['check_status']=='pass' for c in authored)
            if summary['one_shot_pass'] and report[phase+'_passed'] != len(expected):
                flags.append('false_pass')
    elif summary['status'] in ('verified','did_not_pass'):
        flags.append('grade_missing')
    report['audit_flags'] = ','.join(sorted(set(flags)))
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('batch', type=Path)
    parser.add_argument('controls', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    seen = set()
    records = [audit(p.parent,args.controls,seen) for p in sorted(args.batch.glob('B*/*/summary.json'))]
    if not records:
        raise SystemExit('No complete runs')
    fields = list(dict.fromkeys(k for r in records for k in r))
    with args.output.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream,fieldnames=fields)
        writer.writeheader()
        writer.writerows(records)
    print('Attempts',len(records),'threads',len(seen),'flags',Counter(r['audit_flags'] for r in records))


if __name__ == '__main__':
    main()
