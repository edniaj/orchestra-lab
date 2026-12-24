"""Offline regression tests. Use --replay NEW_DIRECTORY for archived pilots."""
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
import unittest
from unittest.mock import patch
import zipfile

import regression_v2 as grader
import cases


FIRST = 'exchange.test_flow.Payments.test_first'
SECOND = 'exchange.test_flow.Payments.test_second'
OTHER = 'exchange.test_flow.Returns.test_first'


def outcomes(*pairs):
    return dict(complete=True, process_error=False,
                checks=[dict(id=name, status=status) for name, status in pairs])


class RegressionTests(unittest.TestCase):
    def setUp(self):
        policy = 'exchange/policy.py'
        self.case = dict(starter={}, updates=[{}, {}, {}, {}],
                         reference={policy: 'reference', 'exchange/ledger.py': 'base'},
                         alternate={policy: 'alternate'},
                         mutants=[{policy: 'fault_0'}, {policy: 'fault_1'}])
        self.packet = dict(mission='P01', fingerprint=cases.fingerprint(self.case),
                           tests=[dict(path='exchange/test_flow.py', before=None, after='suite')],
                           passedTests=[FIRST, SECOND], starter=None)
        self.results = {
            'reference': outcomes((FIRST, 'pass'), (SECOND, 'pass')),
            'alternate': outcomes((SECOND, 'pass'), (FIRST, 'pass')),
            'fault_0': outcomes((SECOND, 'error'), (FIRST, 'fail')),
            'fault_1': outcomes((FIRST, 'pass'), (SECOND, 'pass')),
        }
        self.seen = []

        def check(case, stage, overlay, kind):
            self.assertIs(case, self.case)
            self.assertEqual((stage, kind), (4, 'regressions'))
            self.assertEqual(overlay['exchange/test_flow.py'], 'suite')
            version = overlay[policy]
            if version.startswith('fault_'):
                self.assertEqual(overlay['exchange/ledger.py'], 'base')
            self.seen.append(version)
            return self.results[version]

        for mock in (patch.object(cases, 'get', return_value=self.case),
                     patch.object(grader.judge, 'check', side_effect=check)):
            mock.start()
            self.addCleanup(mock.stop)

    def test_mutant_requires_one_identical_test_and_ignores_order(self):
        self.packet['starter'] = outcomes((FIRST, 'error'))
        actual = grader.evaluate(self.packet)
        self.assertFalse(actual['starter_detects'])
        self.assertTrue(actual['mutant_detects'])
        self.assertTrue(actual['detects'])
        self.assertEqual(actual['detected_by_fault'], {'fault_0': [FIRST], 'fault_1': []})
        self.assertCountEqual(self.seen, self.results)

    def test_starter_alone_suffices_and_all_versions_still_run(self):
        self.packet['starter'] = outcomes((SECOND, 'fail'))
        self.results['alternate'] = outcomes((FIRST, 'error'))
        actual = grader.evaluate(self.packet)
        self.assertEqual(actual['starter_ids'], [SECOND])
        self.assertTrue(actual['starter_detects'])
        self.assertFalse(actual['mutant_detects'])
        self.assertTrue(actual['detects'])
        self.assertCountEqual(self.seen, self.results)

    def test_wrong_id_in_any_leg_is_not_credit(self):
        for version in self.results:
            if version == 'fault_1':
                continue
            with self.subTest(version=version):
                wrong = outcomes((OTHER, 'fail' if version == 'fault_0' else 'pass'))
                with patch.dict(self.results, {version: wrong}):
                    self.assertFalse(grader.evaluate(self.packet)['detects'])
        self.packet['passedTests'] = [OTHER]
        self.packet['starter'] = outcomes((FIRST, 'fail'))
        self.assertFalse(grader.evaluate(self.packet)['detects'])

    def test_only_assertion_failures_count(self):
        for status in ('skip', 'error', 'expected_failure', 'unexpected_success', 'pass'):
            with self.subTest(status=status):
                self.packet['starter'] = self.results['fault_0'] = outcomes((FIRST, status))
                self.assertFalse(grader.evaluate(self.packet)['detects'])

    def test_no_tests_no_credit_even_with_passed_names(self):
        self.packet.update(tests=[], starter=outcomes((FIRST, 'fail')))
        self.assertFalse(grader.evaluate(self.packet)['detects'])
        self.assertEqual(self.seen, [])

    def test_all_checks_run_without_final_passes(self):
        self.packet['passedTests'] = []
        self.assertFalse(grader.evaluate(self.packet)['detects'])
        self.assertCountEqual(self.seen, self.results)

    def test_unrun_methods_on_failed_setup_are_not_passes(self):
        for fixture in ('setUpClass (exchange.test_flow.Payments)', 'setUpModule (exchange.test_flow)'):
            self.results['alternate'] = outcomes((FIRST, 'pass'), (fixture, 'error'))
            self.assertFalse(grader.evaluate(self.packet)['detects'])

    def test_unrelated_control_errors_do_not_mask_a_valid_test(self):
        self.results['reference'] = outcomes((OTHER, 'error'), (FIRST, 'pass'))
        self.assertTrue(grader.evaluate(self.packet)['mutant_detects'])

    def test_wrong_fingerprint_or_product_edit_rejected_before_execution(self):
        for changes in (dict(fingerprint='changed'),
                        dict(tests=[dict(path='exchange/policy.py', before=None, after='code')]),
                        dict(tests=[dict(path='exchange/test_flow.py', before='old', after='code')])):
            with self.assertRaises(ValueError):
                grader.evaluate({**self.packet, **changes})
        self.assertEqual(self.seen, [])

    def test_process_failures_or_incomplete_runs_never_grade(self):
        for flag, value in [('complete', False), ('process_error', True)]:
            with patch.dict(self.results['fault_1'], {flag: value}), self.assertRaises(RuntimeError):
                grader.evaluate(self.packet)


def replay_pilots(destination):
    """Exercise the stdin interface on archived tests, without touching the originals."""
    expected = {'P01': (1, 6, 4), 'P03': (6, 3, 2), 'P05': (0, 6, 5)}
    source = cases.HERE / 'results' / 'pilots' / 'evidence.zip'
    module = Path(grader.__file__)
    with zipfile.ZipFile(source) as archive:
        hashes = json.loads(archive.read('sha256.json'))

        def read(name):
            data = archive.read(name)
            if sha256(data).hexdigest() != hashes[name]:
                raise ValueError('Changed archive entry ' + name)
            return json.loads(data)

        protocol = read('protocol.json')
        block = cases.fingerprint(protocol)
        if block != '41f3690dd59406d3c4f1402288a6e067f676018fe7b55d6a8c587003c27136ba':
            raise ValueError('Unexpected pilot protocol')
        destination.mkdir(parents=True, exist_ok=False)
        for mission, counts in expected.items():
            slot = mission + '-0-A'
            manifest = read(slot + '/manifest.json')
            original = read(slot + '/result.json')
            evaluation = read(slot + '/evaluation.json')
            patch_path = slot + '/changes.json'
            changes = read(patch_path)
            if (manifest['block_id'] != block or manifest['fixture'] != protocol['fixtures'][mission]
                    or manifest['runId'] != original['run_id'] or hashes[patch_path] != original['patch_hash']):
                raise ValueError('Mismatched pilot evidence ' + slot)
            packet = dict(mission=mission, fingerprint=manifest['fixture'],
                          tests=[edit for edit in changes if edit['before'] is None
                                 and re.fullmatch(r'exchange/test_\w+\.py', edit['path'])],
                          passedTests=[row['id'] for row in evaluation['public']['checks']
                                       if row['status'] == 'pass' and row['id'].startswith('exchange.test_')],
                          starter=evaluation['regressions'])
            result = json.loads(subprocess.check_output(
                [sys.executable, '-B', str(module)], input=json.dumps(packet).encode('utf8')))
            actual = (len(result['starter_ids']), len(result['portable_ids']),
                      sum(bool(ids) for ids in result['detected_by_fault'].values()))
            receipt = dict(slot=slot, original_block=block, run_id=manifest['runId'],
                           patch_hash=hashes[patch_path], evaluation_hash=hashes[slot + '/evaluation.json'],
                           grader_hash=sha256(module.read_bytes()).hexdigest(),
                           original_detects=evaluation['detects'], regression_v2=result)
            with (destination / (slot + '.json')).open('x', encoding='utf8') as f:
                json.dump(receipt, f, sort_keys=True, indent=2)
            if (actual != counts or evaluation['detects'] != result['starter_detects']
                    or not result['mutant_detects'] or not result['detects']
                    or len(result['mutants']) != len(cases.get(mission)['mutants'])):
                raise AssertionError((slot, actual, counts))
            print(slot, actual, 'of', len(result['mutants']), 'faults', flush=True)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--replay':
        replay_pilots(Path(sys.argv[2]))
    else:
        unittest.main()
