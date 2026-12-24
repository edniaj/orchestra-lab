"""Replay only newly submitted regression tests against the frozen controls.

Read a single JSON packet on stdin. The runner supplies the original starter
result and the full test IDs that passed on the final submission.
"""
from concurrent.futures import ThreadPoolExecutor
import json
import re
import sys

# Import the local judge before runtime prepends the legacy study directory.
import judge
import cases


def _ids(result, status):
    """Keep unrelated errors local to their test, class or module."""
    if result.get('process_error') or not result.get('complete'):
        raise RuntimeError('Incomplete regression check')
    checks = result['checks']
    rows = {row['id']: row['status'] for row in checks}
    if len(rows) != len(checks):
        raise ValueError('Duplicate regression outcome')
    # The original driver initializes every selected method as passing. A
    # failed class/module setup leaves those methods unrun, with a separate
    # unittest fixture outcome naming the affected scope.
    blocked = tuple(match[1] + '.' for name in rows
                    if (match := re.fullmatch(r'setUp(?:Class|Module) \((.+)\)', name)))
    return {name for name, outcome in rows.items()
            if outcome == status and not name.startswith(blocked)}


def _replay(case, tests):
    versions = {key: case[key] for key in ('reference', 'alternate')}
    versions.update({f'fault_{i}': {**case['reference'], **fault}
                     for i, fault in enumerate(case['mutants'])})

    def check(pair):
        name, patch = pair
        if patch.keys() & tests.keys():
            raise ValueError('Test file would replace a control')
        # Each replay gets a fresh sandbox, always starting from its own
        # overlay. No participant implementation goes into these replays.
        result = judge.check(case, 4, {**patch, **tests}, 'regressions')
        return name, result

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = dict(pool.map(check, versions.items()))
    controls = {k: outcomes.pop(k) for k in ('reference', 'alternate')}
    return controls, outcomes


def evaluate(packet):
    mission = packet['mission']
    case = cases.get(mission)
    if packet['fingerprint'] != cases.fingerprint(case):
        raise ValueError('Case was modified')
    edits = packet['tests']
    if not isinstance(edits, list) or any(
            edit['before'] is not None or not re.fullmatch(r'exchange/test_\w+\.py', edit['path'])
            for edit in edits):
        raise ValueError('Expected newly added regression test files')
    tests = judge.validated(edits)
    if tests.keys() & cases.view(case, 4).keys():
        raise ValueError('Test file already exists')
    modules = tuple(path[:-3].replace('/', '.') + '.' for path in tests)
    passed = packet['passedTests']
    if not isinstance(passed, list) or not all(isinstance(name, str) for name in passed):
        raise ValueError('Expected final test IDs')
    final = {name for name in passed if name.startswith(modules)}
    starter = packet['starter']
    # Always gather both controls and all faults, even after a starter hit or
    # when no new test passed on the final submission.
    controls, mutants = _replay(case, tests) if tests else ({}, {})
    starter_ids = final & _ids(starter, 'fail') if starter is not None else set()
    portable = final.copy()
    for result in controls.values():
        portable &= _ids(result, 'pass')
    by_fault = {key: sorted(portable & _ids(result, 'fail'))
                for key, result in mutants.items()}
    mutant_ids = sorted({name for hits in by_fault.values() for name in hits})
    return dict(mission=mission, fingerprint=packet['fingerprint'],
                test_fingerprint=cases.fingerprint(tests),
                detects=bool(starter_ids or mutant_ids),
                starter_detects=bool(starter_ids), mutant_detects=bool(mutant_ids),
                final_ids=sorted(final), portable_ids=sorted(portable),
                starter_ids=sorted(starter_ids), mutant_ids=mutant_ids,
                detected_by_fault=by_fault, controls=controls, mutants=mutants)


if __name__ == '__main__':
    print(json.dumps(evaluate(json.load(sys.stdin.buffer)), allow_nan=False))
