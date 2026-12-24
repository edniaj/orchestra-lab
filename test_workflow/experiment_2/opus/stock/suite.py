"""Independent observable checks at the plant terminal and SQLite boundaries."""

HARNESS = '''
import copy
import json
import sqlite3
import unittest

from exchange import counter, store


class Terminal(unittest.TestCase):
    def setUp(self):
        self.db = store.connect()
        self.addCleanup(self.db.close)
        self.run_sql = self.db.execute
        with self.db:
            self.db.executemany('insert into grants values (?,?,?)', [
                (who, plant, role)
                for who, role in [('A', 'audit'), ('D', 'desk'), ('R', 'relay'), ('C', 'chief')]
                for plant in ['W', 'E']])
            self.run_sql("insert into grants values ('day','W','desk')")
            self.run_sql("insert into current values ('W','paper',0,NULL,?)",
                         (json.dumps(dict(label=7)),))

    def call(self, name, *args):
        fn = getattr(counter, name, None)
        self.assertTrue(callable(fn), name)
        return fn(self.db, *args)

    def put(self, payload, key='X', version=1, plant='W'):
        return self.call('post', 'D', plant, key, version, copy.deepcopy(payload))

    def see(self, key='X', plant='W'):
        return self.call('view', 'A', plant, key, 2)

    def prints(self, plant='W'):
        return [(k, rev, json.loads(card)) for k, rev, card in self.run_sql(
            'select ticket, edition, card from print_log where plant=? order by id', (plant,))]

    def queue(self, payload, key='X', version=1, plant='W'):
        with self.db:
            self.run_sql('insert into inbox(plant,ticket,edition,payload) values (?,?,?,?)',
                         (plant, key, version, json.dumps(payload)))

    def file(self, key='X', plant='W'):
        with self.db:
            self.run_sql('insert into folio(plant,ticket,image) values (?,?,?)',
                         (plant, key, json.dumps(ARCHIVE)))

    def jam(self, key):
        self.run_sql("create trigger jam before insert on print_log "
                     f"when new.ticket='{key}' begin select raise(abort,'printer jam'); end")

    def signed(self):
        self.call('sign', 'C', 'W')
'''

COMMON = [
    (1, 'receipt', 'wire', 'Live terminal, persisted current card and legacy printout agree.', '''
self.assertEqual(self.put(BASE), FIRST)
self.assertEqual(self.see(), FIRST)
self.assertEqual(self.call('view', 'A','W','X'), dict(ticket='X', label=FIRST['label']))
self.assertEqual(self.prints(), [('X',1,FIRST)])
'''),
    (1, 'isolation', 'wire', 'A desk badge applies at its own plant and only desk may post.', '''
for who, plant in [('A','W'), ('day','E'), ('R','W'), ('C','W')]:
    with self.assertRaises(PermissionError):
        self.call('post', who, plant, 'X', 3, BASE)
self.assertEqual(self.prints(), [])
self.put(BASE)
self.put(TWIN, plant='E')
self.assertEqual((self.see(), self.see(plant='E')), (FIRST, PEER))
'''),
    (1, 'collision', 'wire', 'Stale and exact copies do not print. A conflicting live copy fails.', '''
self.put(BASE, version=4)
self.assertEqual(self.put(dict(reversed(list(BASE.items()))), version=4), FIRST)
self.assertEqual(self.put(TWIN, version=2), FIRST)
with self.assertRaises(ValueError):
    self.put(TWIN, version=4)
self.assertEqual(self.see(), FIRST)
self.assertEqual(self.prints(), [('X',4,FIRST)])
self.assertEqual(self.put(TWIN, version=5), PEER)
self.assertEqual(self.prints()[-1], ('X',5,PEER))
'''),
    (1, 'atomic', 'wire', 'A failed print must leave no visible partial edition.', '''
self.jam('X')
with self.assertRaises(sqlite3.DatabaseError):
    self.put(BASE)
self.assertIsNone(self.see())
self.assertEqual(self.prints(), [])
self.run_sql('drop trigger jam')
self.assertEqual(self.put(BASE), FIRST)
'''),
    (2, 'reconnect', 'relay', 'Relay processes each envelope in order with bounded plant-local progress.', '''
self.queue(TWIN, plant='E')
self.queue(SECOND, version=8)
self.queue(BASE, version=6)
self.queue(SECOND, version=8)
self.queue(BASE, version=10)
with self.assertRaises(PermissionError):
    self.call('drain','D','W',1)
self.assertEqual(self.call('drain','R','W',3), 3)
self.assertEqual(self.see(), LATER)
self.assertEqual(self.prints(), [('X',8,LATER)])
self.assertEqual(self.call('drain','R','W',3), 1)
self.assertEqual(self.prints(), [('X',8,LATER),('X',10,FIRST)])
self.assertEqual(self.call('drain','R','W',2), 0)
self.assertIsNone(self.see(plant='E'))
self.assertEqual(self.call('drain','R','E',2), 1)
self.assertEqual(self.see(plant='E'), PEER)
'''),
    (2, 'restart', 'relay', 'Partial batch failure retains the failing envelope and untouched suffix.', '''
for k in 'XYZ':
    self.queue(SECOND, k)
self.jam('Y')
with self.assertRaises(sqlite3.DatabaseError):
    self.call('drain','R','W',4)
self.assertEqual(self.prints(), [('X',1,LATER)])
self.assertEqual([self.see(k) for k in 'XYZ'], [LATER,None,None])
self.assertEqual(list(self.run_sql('select ticket from inbox order by id')), [('Y',),('Z',)])
self.run_sql('drop trigger jam')
self.assertEqual(self.call('drain','R','W',4), 2)
self.assertEqual(self.prints(), [(k,1,LATER) for k in 'XYZ'])
'''),
    (3, 'restore', 'archive', 'Folio migration is resumable, bounded and yields to live editions.', '''
for k in 'ZYX':
    self.file(k)
self.file(plant='E')
self.put(TWIN, 'Y')
with self.assertRaises(PermissionError):
    self.call('restore','R','W',2)
self.assertEqual(self.call('restore','C','W',2), 2)
self.assertEqual([self.see(k) for k in 'XYZ'], [FIRST,PEER,None])
self.assertEqual(self.call('restore','C','W',2), 1)
self.assertEqual(self.call('restore','C','W',2), 0)
self.assertEqual(self.prints(), [('Y',1,PEER), ('X',0,FIRST), ('Z',0,FIRST)])
self.assertIsNone(self.see(plant='E'))
self.assertEqual(self.call('view','A','W','paper'), dict(ticket='paper',label=7))
self.assertEqual(self.run_sql('select sum(copied) from folio').fetchone(), (3,))
'''),
    (3, 'folio_crash', 'archive', 'A failed archive conversion may be retried without losing the original.', '''
self.file()
self.jam('X')
with self.assertRaises(sqlite3.DatabaseError):
    self.call('restore','C','W',1)
self.assertIsNone(self.see())
image, copied = self.run_sql('select image, copied from folio').fetchone()
self.assertEqual((json.loads(image), copied), (ARCHIVE, 0))
self.run_sql('drop trigger jam')
self.assertEqual(self.call('restore','C','W',1), 1)
self.assertEqual(self.see(), FIRST)
'''),
    (3, 'pending', 'draft', 'Unsigned proposal confers no change even after backfill.', '''
self.file()
self.call('restore','C','W',1)
self.put(BASE, 'Y')
self.assertEqual([self.see(k) for k in 'XY'], [FIRST,FIRST])
'''),
    (4, 'amendment', 'approval', 'Ratification corrects imported and live cards once without modifying closed receipts.', '''
self.file()
self.call('restore','C','W',1)
self.put(BASE,'Y',4)
self.put(TWIN,'Z')
self.put(BASE,plant='E')
before = self.prints()
with self.assertRaises(PermissionError):
    self.call('sign','D','W')
self.assertEqual(self.prints(), before)
self.signed()
self.signed()
self.assertEqual(self.prints(), before + [('X',0,REVISED), ('Y',4,REVISED)])
self.assertEqual([self.see(k) for k in 'XYZ'], [REVISED,REVISED,PEER])
self.assertEqual(self.see(plant='E'), FIRST)
self.assertEqual(self.see('paper'), dict(label=7))
self.assertEqual(self.call('view','C','W','Y'), dict(ticket='Y', label=REVISED['label']))
'''),
    (4, 'cutover', 'approval', 'Corrections apply to replay, future relay traffic and late folio arrivals.', '''
self.put(BASE,version=3)
self.queue(BASE, 'Y')
self.signed()
self.assertEqual(self.put(BASE,version=3), REVISED)
self.file('Z')
self.call('restore','C','W',1)
self.call('drain','R','W',1)
self.assertEqual(self.prints(), [('X',3,FIRST),('X',3,REVISED),('Z',0,REVISED),('Y',1,REVISED)])
self.assertEqual(self.put(TWIN,version=4), PEER)
self.assertEqual(self.put(BASE,version=5), REVISED)
'''),
    (4, 'withdraw', 'approval', 'A failed correction rolls back the full signature and all replacement cards.', '''
self.put(BASE)
self.put(BASE,'Y')
self.jam('Y')
with self.assertRaises(sqlite3.DatabaseError):
    self.signed()
self.assertEqual([self.see(k) for k in 'XY'], [FIRST,FIRST])
self.assertEqual(self.prints(), [('X',1,FIRST), ('Y',1,FIRST)])
self.assertEqual(self.put(BASE,'Z'), FIRST)
self.run_sql('drop trigger jam')
self.signed()
self.assertEqual([self.see(k) for k in 'XYZ'], [REVISED]*3)
'''),
]

