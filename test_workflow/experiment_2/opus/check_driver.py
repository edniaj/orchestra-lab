"""Executed in a fresh AppContainer process with a read-only, per-revision tree."""
import io
import json
import sys
import unittest
from pathlib import Path


def tests(suite):
    for obj in suite:
        if isinstance(obj, unittest.TestSuite):
            yield from tests(obj)
        else:
            yield obj


def run():
    config = json.loads(Path('selection.json').read_bytes())
    names = set(config['methods'])
    category = config['kind']
    loader = unittest.TestLoader()
    def discover(directory):
        root = Path(directory)
        result = []
        for path in sorted(root.glob('test_*.py')):
            result.extend(tests(loader.loadTestsFromName(directory+'.'+path.stem)))
        return result
    selected = discover('hidden' if category == 'private' else 'public') if category != 'regressions' else []
    if category in ('regressions','public'):
        selected.extend(discover('exchange'))
    if category=='private':
        selected = [t for t in selected if t._testMethodName in names or isinstance(t,unittest.loader._FailedTest)]
    output = io.StringIO()
    suite = unittest.TestSuite(selected)
    result = unittest.TextTestRunner(stream=output, verbosity=2).run(suite)
    verdict = {t.id():'pass' for t in selected}
    for status,rows in [('skip',result.skipped),('fail',result.failures),('error',result.errors),
                        ('expected_failure',result.expectedFailures)]:
        for t,_ in rows:
            ident = getattr(t,'test_case',t).id()
            verdict[ident]=status
    for t in result.unexpectedSuccesses:
        verdict[t.id()]='unexpected_success'
    checks=[dict(id=k,status=v) for k,v in sorted(verdict.items())]
    print('ORCHESTRA_RESULT='+json.dumps(dict(checks=checks,count=result.testsRun,
          log=output.getvalue()[-16000:], loader_errors=loader.errors, ok=result.wasSuccessful())))


if __name__=='__main__':
    run()
