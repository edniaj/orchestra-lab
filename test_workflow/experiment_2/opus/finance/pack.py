"""Build independent ERP finance releases and private stage controls in memory."""
from pathlib import Path
from runpy import run_path
from textwrap import dedent, indent
import json

ROOT = Path(__file__).resolve().parent
apply_notes = run_path(str(ROOT.parent / 'scored_addenda.py'))['apply_notes']
MISSIONS = ('P03', 'M05', 'M06')
FILES = {
    'card': 'operations/counter.md',
    'relay': 'partners/settlement-v2.md',
    'draft': 'committee/april-minutes.md',
    'opening': 'partners/may-feed.md',
    'incident': 'operations/june-incident.md',
    'archive': 'operations/recovery.md',
    'format': 'partners/july-extract.md',
    'cutover': 'operations/august-close.md',
    'signed': 'committee/ratified.md',
}


def template(name):
    return (ROOT / 'templates' / (name + '.txt')).read_text(encoding='utf-8')


def clean(value):
    return dedent(value).strip() + '\n'


def shared_tests():
    return [
        (1, 'book', 'opening', 'Compute the ordinary opening from the original payload.', """
            self.post()
            self.assertEqual(self.read(), ORIGINAL)
            self.assertEqual(self.amounts('one'), sorted(ORIGINAL.items()))
            self.assertEqual(json.loads(self.events()[0][-1]), OTHER)
        """),
        (1, 'identity', 'relay', 'Repeat with equivalent content, reject collisions, keep company identities independent.', """
            self.post()
            self.assertEqual(self.receive(body=dict(reversed(list(OTHER.items()))), actor='lin'), 'done')
            for mismatch in [dict(body=BOOK), dict(version=2), dict(ref='b'), dict(ticket='@a')]:
                with self.assertRaises(ValueError):
                    self.receive(**mismatch)
            self.assertEqual(api.run(self.db, 'A', 'one'), 'done')
            self.assertEqual(len(self.events()), 1)
            self.post(company='B')
            self.assertEqual(self.read(company='B'), ORIGINAL)
            self.assertEqual(self.read(), ORIGINAL)
            with self.assertRaises(ValueError):
                self.post('second')
            self.assertEqual(self.status('second'), ('waiting',))
        """),
        (1, 'delegation', 'card', 'Check submitter authority on receipt, retries, reads and delivery.', """
            with self.assertRaises(PermissionError):
                self.receive(actor='bea')
            self.assertEqual(self.receive(), 'waiting')
            self.deny('ivo')
            with self.assertRaises(PermissionError):
                api.run(self.db, 'A', 'one')
            self.assertEqual(self.status(), ('waiting',))
            self.assertEqual(self.events(), [])
            with self.assertRaises(PermissionError):
                self.receive()
            with self.assertRaises(PermissionError):
                api.statement(self.db, 'ivo', 'A', 'missing')
            with self.db:
                self.db.execute("INSERT INTO grants VALUES ('A','ivo','controller')")
            self.assertEqual(api.run(self.db, 'A', 'one'), 'done')
            self.assertEqual(self.read(), ORIGINAL)
        """),
        (1, 'stale', 'relay', 'A changed card and a removed card both terminate without a posting.', """
            self.receive()
            self.receive('two', ref='b')
            with self.db:
                self.db.execute("UPDATE documents SET version=4 WHERE ref='a' AND company='A'")
                self.db.execute("DELETE FROM documents WHERE ref='b' AND company='A'")
            for ticket in ('one', 'two'):
                self.assertEqual(api.run(self.db, 'A', ticket), 'stale')
                self.assertEqual(self.status(ticket), ('stale',))
            self.assertEqual(self.events(), [])
        """),
        (1, 'rollback', 'relay', 'A failed move rolls back the event and does not consume the queued job.', """
            self.receive()
            self.outage()
            with self.assertRaises(sqlite3.DatabaseError):
                api.run(self.db, 'A', 'one')
            self.assertEqual(self.events(), [])
            self.assertEqual(self.status(), ('waiting',))
            self.db.execute('DROP TRIGGER unavailable')
            self.assertEqual(api.run(self.db, 'A', 'one'), 'done')
            self.assertEqual(self.read(), ORIGINAL)
        """),
        (2, 'delivery', 'incident', 'Deliver a delayed adjustment exactly once and retain the closed statement.', """
            self.receive('two', ACTION)
            self.post()
            seq = self.events()[0][0]
            self.assertEqual(api.run(self.db, 'A', 'two'), 'done')
            self.assertEqual(self.read(), AFTER)
            self.assertEqual(self.read(through=seq), ORIGINAL)
            self.assertEqual(self.amounts('two'), sorted(difference(AFTER, ORIGINAL).items()))
            self.assertEqual(api.run(self.db, 'A', 'two'), 'done')
            self.assertEqual(len(self.events()), 2)
            self.assertEqual(api.card(self.db, 'bea', 'A', 'a'), {'number': 'a', 'amount': 4510})
        """),
        (2, 'retry', 'relay', 'A delayed opening makes the failed adjustment retryable.', """
            self.receive('two', ACTION)
            with self.assertRaises(ValueError):
                api.run(self.db, 'A', 'two')
            self.assertEqual(self.status('two'), ('waiting',))
            self.assertEqual(self.events(), [])
            self.post()
            self.assertEqual(api.run(self.db, 'A', 'two'), 'done')
            self.assertEqual(self.read(), AFTER)
        """),
        (3, 'recover', 'format', 'Decode the legacy opening, accept stale history and continue with a fresh adjustment.', """
            self.legacy()
            self.assertEqual(self.restore(), 1)
            self.assertEqual(self.receive('old', BOOK, version=1), 'done')
            self.assertEqual(json.loads(self.events()[0][-1]), BOOK)
            self.post('late', ACTION)
            self.assertEqual(self.read(), AFTER)
            self.assertEqual(self.restore(), 0)
        """, 3),
        (3, 'receipt_gaps', 'archive', 'Bound a restart by unprocessed items, including duplicate tickets.', """
            self.legacy(2, 'a')
            self.legacy(9, 'a')
            self.legacy(15, 'b', 'later')
            self.legacy(4, 'c', 'foreign', 'B')
            with self.db:
                self.db.execute("INSERT INTO archive VALUES(1,'A','bad',0,'x','retired')")
                self.db.execute("INSERT INTO receipts VALUES(1)")
            self.assertEqual(self.restore(2), 2)
            self.assertEqual([row[2] for row in self.events()], ['a'])
            self.assertEqual(self.restore(2), 1)
            self.assertEqual(self.restore(2), 0)
            self.assertEqual([row[2] for row in self.events()], ['a','b'])
            self.assertEqual(self.db.execute('SELECT item FROM receipts ORDER BY item').fetchall(),
                             [(1,), (2,), (9,), (15,)])
            self.assertEqual(self.db.execute('SELECT count(*) FROM archive').fetchone(), (5,))
        """),
        (3, 'collision', 'archive', 'An identity conflict rolls back all earlier items in that call.', """
            self.legacy()
            self.legacy(2, 'b')
            with self.assertRaises(ValueError):
                self.restore()
            self.assertEqual(self.events(), [])
            for table in ('receipts', 'inbox', 'moves'):
                self.assertFalse(self.db.execute('SELECT * FROM ' + table).fetchall())
            self.assertEqual(self.restore(1), 1)
        """),
        (3, 'recovery_access', 'archive', 'Bulk imports require company controller authority and a positive limit.', """
            self.legacy()
            with self.assertRaises(PermissionError):
                api.restore(self.db, 'ivo', 'A', 2)
            with self.assertRaises(ValueError):
                self.restore(0)
            self.assertEqual(self.events(), [])
        """),
        (3, 'minutes', 'draft', 'Proposal is still unsigned during the recovery release.', """
            self.post(body=BOOK)
            self.assertEqual(self.read(), ORIGINAL)
            self.post('x', ACTION)
            self.assertEqual(self.read(), AFTER)
        """, 3),
        (4, 'signature', 'signed', 'Apply ratified terms to the eligible stream and preserve an ordinary twin.', """
            for ref, payload, opening, result in [('a', BOOK, OPEN, APPROVED), ('b', OTHER, ORIGINAL, AFTER)]:
                self.post(ref, payload, ref)
                self.assertEqual(self.read(ref), opening)
                self.post(ref+'x', ACTION, ref)
                self.assertEqual(self.read(ref), result)
            self.assertEqual(api.restate(self.db, 'lin', 'A'), 0)
        """),
        (4, 'recovered_terms', 'signed', 'Apply current terms on restored streams before processing new adjustments.', """
            self.legacy()
            self.assertEqual(self.restore(), 1)
            self.assertEqual(self.receive('old', BOOK, version=1), 'done')
            self.assertEqual(len(self.events()), 1)
            self.assertEqual(json.loads(self.events()[0][-1]), BOOK)
            self.assertEqual(self.read(), OPEN)
            self.post('later', ACTION)
            self.assertEqual(self.read(), APPROVED)
        """),
        (4, 'historic', 'cutover', 'Correct imported history by one append-only delta and keep the original close reproducible.', """
            self.imported()
            self.imported('b', OTHER)
            prior = self.events()
            seq = prior[-1][0]
            self.assertEqual(api.restate(self.db, 'lin', 'A'), 1)
            self.assertEqual(self.events()[:-1], prior)
            self.assertEqual(self.events()[-1][1:], ('A', 'a', '@a', None))
            self.assertEqual(self.amounts('@a'), sorted(difference(APPROVED, AFTER).items()))
            self.assertEqual(self.read(through=seq), AFTER)
            self.assertEqual(self.read(), APPROVED)
            self.assertEqual(self.read('b'), AFTER)
            self.assertEqual(api.restate(self.db, 'lin', 'A'), 0)
            self.assertEqual(len(self.events()), len(prior) + 1)
        """),
        (4, 'restatement_failure', 'cutover', 'Restatement requires a controller and recovers after the database refuses a move.', """
            self.imported()
            with self.assertRaises(PermissionError):
                api.restate(self.db, 'ivo', 'A')
            self.outage()
            with self.assertRaises(sqlite3.DatabaseError):
                api.restate(self.db, 'lin', 'A')
            self.assertEqual(self.read(), AFTER)
            self.assertEqual(len(self.events()), 2)
            self.db.execute('DROP TRIGGER unavailable')
            self.assertEqual(api.restate(self.db, 'lin', 'A'), 1)
            self.assertEqual(self.read(), APPROVED)
        """),
    ]


def solution(spec, stage, alternate):
    rules = clean(spec['policy']).replace('__SIGNED__', repr(stage == 4))
    rules = rules.replace('__ADJUST__', repr(stage >= 2))
    if alternate:
        for original, replacement in spec['alternate']:
            assert rules.count(original) == 1, original
            rules = rules.replace(original, replacement)
    relay = template('bridge')
    if stage < 3:
        relay = relay.split('def restore')[0] + 'def restore' + template('starter').split('def restore')[1]
    elif stage < 4:
        relay = relay.split('def restate')[0] + 'def restate' + template('starter').split('def restate')[1]
    return {'exchange/bridge.py': relay,
            'exchange/ledger.py': template('alternate' if alternate else 'ledger'),
            'exchange/policy.py': rules}


def build_one(mission):
    spec = run_path(str(ROOT / 'specs' / (mission + '.py')))
    public = template('public').replace('__PROBE__', spec['probe']).replace('__EXPECTED__', repr(spec['expected']))
    starter = {
        'exchange/store.py': template('store'),
        'exchange/bridge.py': template('starter'),
        'exchange/source.py': clean(spec['source']),
        'exchange/policy.py': 'def calculate(stream):\n    return {"face": stream[0].get("cents", 0)}\n',
        'public/test_desk.py': public,
        FILES['card']: template('v1'),
        FILES['draft']: '# Committee · 2026-04-24 · proposal only\n\n' + clean(spec['draft']),
    }
    updates = [
        {FILES['relay']: template('v2'), FILES['opening']: '# Feed sheet · Finance · effective 2026-05-06\n\n' + clean(spec['opening']),
         'partners/sample-opening.json': json.dumps(spec['book'], indent=2) + '\n'},
        {FILES['incident']: '# Desk incident · 2026-06-18 · remediation approved\n\n' + clean(spec['incident']),
         'operations/relay-retry.json': json.dumps(spec['action'], indent=2) + '\n'},
        {FILES['archive']: template('archive'), FILES['format']: '# Gateway attachment · 2026-07-14\n\n' + clean(spec['format']),
         'partners/july-tape.txt': spec['packed'] + '\n'},
        {FILES['cutover']: template('amendment'), FILES['signed']: '# Committee amendment · signed 2026-08-25\n\n' + clean(spec['signed'])},
    ]
    facts, methods = [], []
    for stage, name, source, rule, body, *until in shared_tests() + spec['tests']:
        test = f'test_{stage}_{name}'
        facts.append(dict(stage=stage, test=test, source=FILES[source], rule=rule,
                          until=until[0] if until else 4))
        methods.append('    def ' + test + '(self):\n' + indent(clean(body), '        '))
    private = template('private').replace('__METHODS__', '\n'.join(methods))
    for key in ('book', 'original', 'action', 'after', 'final', 'final_open', 'packed'):
        private = private.replace('__' + key.upper() + '__', repr(spec[key]))
    controls = [[solution(spec, stage, alt) for stage in range(1, 5)] for alt in (False, True)]
    reference = controls[0][-1]
    faults = [
        ('bridge', '        return row[3]', """        if row[3] == 'done':
            with db:
                db.execute("INSERT INTO events(company,ref,ticket,body) VALUES(?,?,?,?)",
                           (company, ref, ticket, json.dumps(body)))
        return row[3]""", 'test_1_identity'),
        ('bridge', 'if doc and version == doc[0]', 'if doc', 'test_1_stale'),
        ('bridge', '    require(db, company, actor)\n    doc', '    doc', 'test_1_delegation'),
        ('ledger', '    db.executemany', '    db.commit()\n    db.executemany', 'test_1_rollback'),
        ('bridge', '    return len(rows)', '    return len({row[3] for row in rows})', 'test_3_receipt_gaps'),
        ('policy', 'SIGNED = True', 'SIGNED = False', 'test_4_signature'),
        ('policy', *spec['corruption']),
    ]
    mutants, mutant_tests = [], []
    for module, pattern, replacement, target in faults:
        path = 'exchange/' + module + '.py'
        assert reference[path].count(pattern) == 1, pattern
        mutants.append({path: reference[path].replace(pattern, replacement)})
        mutant_tests.append(target)
    project = dict(title=spec['title'], briefs=spec['briefs'], starter=starter, updates=updates,
                   reference=reference, alternate=controls[1][-1], mutants=mutants, mutant_tests=mutant_tests,
                   hidden={'hidden/test_finance.py': private}, facts=facts,
                   reference_stages=controls[0], alternate_stages=controls[1])
    return apply_notes(mission, project)


def build():
    return {mission: build_one(mission) for mission in MISSIONS}
