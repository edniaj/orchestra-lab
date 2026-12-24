"""Post-run sensitivity check. Supply visible support modules during test-only replays.

No model calls, implementation changes or live evidence writes. Require the completed,
audited archive and create a new sibling evidence folder. Run from the project runtime.
"""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import BoundedSemaphore
from unittest.mock import patch
from zipfile import ZipFile
import ast
import csv
import json
import sys

import grade
import plan
import harness as h

SLOTS = BoundedSemaphore(h.runtime.sandbox.CAPACITY)


def fixture_suite(name, stage, changes, kind):
    h.need(stage == 4 and kind == 'regressions', 'Only regression checks may use this adapter')
    files = {k: v for k, v in h.case(name)['starter'].items() if k.startswith('public/')}
    h.need(files, 'Missing supplied modules')
    # With kind=regressions the frozen driver discovers exchange tests only.
    # The supplied files are importable, and their tests cannot count toward detection.
    with SLOTS:
        return h.check(name, changes, files, kind, [])


def imports(entry):
    return any('ImportError' in v['log'] and 'public' in v['log'] or
               'ModuleNotFoundError' in v['log'] and 'public.' in v['log']
               for v in [entry['regressions'], *entry['regression_v2']['controls'].values(),
                         *entry['regression_v2']['mutants'].values()] if v)


def declared(tests):
    """Separate an inherited example from a test declared on the submitted class."""
    return {c['path'][:-3].replace('/', '.') + '.' + cls.name + '.' + fn.name
            for c in tests for cls in ast.parse(c['after']).body if isinstance(cls, ast.ClassDef)
            for fn in cls.body if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef))
            and fn.name.startswith('test')}


def summarize(slot, original, replay, status, tests):
    def faults(x):
        return sum(bool(ids) for ids in x['detected_by_fault'].values())
    old, new = original['regression_v2'], replay['regression_v2']
    h.need(all(old[k] == new[k] for k in ('test_fingerprint', 'fingerprint', 'final_ids', 'mission')),
           'Changed submission or version')
    h.need(set(old['detected_by_fault']) == set(new['detected_by_fault']), 'Changed fault set')
    unchanged = all(old[k] == new[k] for k in ('starter_ids', 'portable_ids', 'detected_by_fault'))
    own = declared(tests)
    def own_hits(rule):
        return len(own & (set(rule['starter_ids']) | set(rule['mutant_ids'])))
    functional = original['public']['passed'] and original['private']['passed']
    h.need((functional and old['detects']) == (status == 'verified'), 'Original verdict mismatch')
    return dict(slot=slot, original_import_error=imports(original), replay_import_error=imports(replay),
                functional=functional, original_starter=len(old['starter_ids']), replay_starter=len(new['starter_ids']),
                original_portable=len(old['portable_ids']), replay_portable=len(new['portable_ids']),
                original_faults=faults(old), replay_faults=faults(new), faults_run=len(new['mutants']),
                undeclared_ids=' '.join(sorted(set(new['final_ids']) - own)),
                original_authored_hits=own_hits(old), replay_authored_hits=own_hits(new),
                unchanged_detection_sets=unchanged, recorded_verified=status == 'verified',
                verified_with_fixtures=functional and new['detects'])


def main(folder, dest):
    prepared = plan.prepare()
    with ZipFile(folder / 'evidence.zip') as archive:
        manifest = json.loads(archive.read('sha256.json'))

        def read(name):
            raw = archive.read(name)
            h.need(h.digest(raw) == manifest[name], 'Changed evidence ' + name)
            return json.loads(raw)

        freeze = read('protocol.json')
        h.need(freeze == prepared['freeze'], 'Protocol drift')
        jobs = []
        for row in freeze['rows']:
            sid, mission = row['slot_id'], row['mission']
            status = read(sid + '/result.json')['status']
            h.need(status in ('verified', 'did_not_pass'), 'Requires completed submissions')
            original = read(sid + '/evaluation.json')
            tests = [c for c in read(sid + '/changes.json') if h.is_test(c['path'])]
            h.need(h.signature(h.edits(tests)) == original['regression_v2']['test_fingerprint'],
                   'Changed test suite')
            jobs.append((sid, mission, original, tests, status))

    h.need(len(jobs) == 9, 'Incomplete comparison')
    dest.mkdir(parents=True, exist_ok=False)
    receipt = dict(block=prepared['block'], adapter=h.digest(Path(__file__).read_bytes()),
                   files={name: {k: h.digest(v.encode('utf8')) for k, v in h.case(name)['starter'].items()
                                 if k.startswith('public/')} for name in plan.DOMAINS.values()})
    (dest/'receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf8')

    def one(job):
        sid, mission, original, tests, status = job
        starter = grade.run(plan.DOMAINS[mission], 4, tests, 'regressions') if tests else None
        packet = dict(mission=mission, image=freeze['images'][mission], fingerprint=freeze['fixtures'][mission],
                      tests=tests, passedTests=[c['id'] for c in original['public']['checks']
                           if c['status']=='pass' and c['id'].startswith('exchange.test_')], starter=starter)
        replay = dict(regressions=starter, regression_v2=grade.grade(packet, 'regression'))
        out = summarize(sid, original, replay, status, tests)
        (dest/(sid+'.json')).write_text(json.dumps(replay, indent=2), encoding='utf8')
        print(sid, 'replayed', flush=True)
        return out

    # Local to this process. All supervisors share the same eight sandbox slots.
    with patch.object(h, 'suite', fixture_suite), ThreadPoolExecutor(max_workers=len(jobs)) as pool:
        rows = sorted(pool.map(one, jobs), key=lambda x: x['slot'])
    with (dest/'comparison.csv').open('x', newline='', encoding='utf8') as output:
        writer = csv.DictWriter(output, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main(Path(sys.argv[1]), Path(sys.argv[2]))
