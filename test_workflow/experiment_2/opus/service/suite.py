"""Journal and client contract checks. Individual product examples live with their releases."""

HARNESS = '''
import copy
import json
import sqlite3
import unittest

from exchange import office, store


class Branch(unittest.TestCase):
    def setUp(self):
        self.db = store.connect()
        self.addCleanup(self.db.close)
        self.sql = self.db.execute
        with self.db:
            self.db.executemany("insert into badges values (?,?,?)", [
                (site,role[0],role) for site in ("N","S")
                for role in ("clerk","archivist","reader")])
            self.sql("insert into badges values ('N','v','reviewer')")
            self.sql("insert into badges values ('S','T','clerk')")

    def api(self, name, *args):
        handler = getattr(office, name, None)
        self.assertTrue(callable(handler), "Missing branch endpoint: " + name)
        return handler(self.db, *copy.deepcopy(args))

    def send(self, code="one", pos=10, body=BASE, member="B"):
        return self.api("post","c","N",member,code,pos,body)

    def series(self, events=STREAM, member="B"):
        for i, event in enumerate(events):
            self.send(str(i),i+1,event,member)
        return self.view(member)

    def view(self, member="B", version=2, through=None):
        tail = [] if through is None else [through]
        return self.api("view","r","N",member,version,*tail)

    def edit(self, changes, revision=1, ticket="T", member="B"):
        return self.api("correct","v","N",member,ticket,revision,changes)

    def journal(self, member="B"):
        return [(r, k, json.loads(body)) for r,k,body in self.sql(
            "select revision,receipt,body from journal where site='N' and member=? order by revision",
            (member,))]

    def paper(self, key, site="N"):
        with self.db:
            self.sql("insert into paper values (?,?,77,?,0)", (site,key,json.dumps(OLD)))

    def migrate(self, limit=4):
        return self.api("migrate","a","N",limit)
'''


CHECKS = [
    (1, "branch", "wire", "Site and role restrictions apply before any append or replay.", '''
with self.assertRaises(PermissionError):
    self.api("post","r","N","B","one",10,BASE)
with self.assertRaises(PermissionError):
    self.api("post","T","N","B","one",10,BASE)
self.assertEqual(self.journal(), [])
self.assertEqual(self.send(), 1)
self.assertEqual(self.api("post","T","S","B","one",11,BASE), 1)
self.assertEqual(self.view(), CARD)
'''),
    (1, "receipt", "wire", "A JSON replay leaves the original receipt and both client views intact.", '''
self.assertEqual(self.send(), 1)
self.assertEqual(self.send(body=dict(reversed(list(BASE.items())))), 1)
with self.assertRaises(ValueError):
    self.send(pos=9)
self.assertEqual(self.journal(), [(1,"one",{"one":[10,BASE]})])
self.assertEqual(self.view(), CARD)
self.assertEqual(self.view(version=1), CARD["value"])
'''),
    (1, "order", "operations", "Business position and receipt break ties independently of recording order.", '''
for index in reversed(range(len(STREAM))):
    self.send(str(index),1,STREAM[index])
self.assertEqual(self.view(), INITIAL)
for index in reversed(range(len(STREAM))):
    self.send(str(9-index),index+1,STREAM[index],"other")
self.assertEqual(self.view("other"), INITIAL)
'''),
    (2, "amend", "incident", "One revision can replace and withdraw records without erasing earlier views.", '''
self.send()
self.send("two",20)
changes = {"one":None, "two":[2,BASE]}
self.assertEqual(self.edit(changes,2), 3)
self.assertEqual(self.edit(changes,2), 3)
self.assertEqual(self.send(), 1)
self.assertEqual(self.journal()[-1], (3,"!T",changes))
self.assertIsNone(self.view(through=0))
self.assertEqual(self.view(through=1), CARD)
self.assertEqual(self.view(), CARD)
self.edit({"two":None},3,"gone")
self.assertIsNone(self.view())
self.assertEqual(self.view(through=3), CARD)
'''),
    (2, "stale", "incident", "Stale, unauthorized, conflicting or partial corrections cannot commit.", '''
self.send()
with self.assertRaises(PermissionError):
    self.api("correct","c","N","B","T",1,{"one":None})
with self.assertRaises(ValueError):
    self.edit({"one":None},0)
with self.assertRaises(ValueError):
    self.edit({"one":None,"unknown":None})
self.edit({"one":None})
with self.assertRaises(ValueError):
    self.edit({"one":[3,BASE]},2)
with self.assertRaises(ValueError):
    self.edit({"one":[3,BASE]},2,"revive")
self.assertEqual(len(self.journal()), 2)
'''),
    (3, "restore", "paper", "Page limits and site isolation preserve source documents and allow resumption.", '''
for member in ("D","B","C"):
    self.paper(member)
self.paper("A","S")
with self.db:
    self.sql("insert into paper values ('N','A',18,null,0)")
with self.assertRaises(PermissionError):
    self.api("migrate","v","N",2)
self.assertEqual(self.migrate(0), 0)
self.assertEqual(self.migrate(2), 2)
self.assertEqual([self.view(k) for k in "BCD"], [CARD,CARD,None])
self.assertEqual(self.migrate(), 1)
self.assertEqual(self.migrate(), 0)
self.assertEqual(self.view("D"), CARD)
self.assertEqual(self.view("A",1), 18)
self.assertEqual(self.sql("select sum(imported) from paper").fetchone()[0], 3)
self.assertEqual(self.sql("select total,original from paper where member='B'").fetchone(), (77,json.dumps(OLD)))
'''),
    (3, "mixed", "format", "A historical event goes before live business even when imported later.", '''
self.paper("B")
for i, event in enumerate(STREAM[1:]):
    self.send(str(i),i+1,event)
self.assertEqual(self.migrate(),1)
self.assertEqual(self.journal()[-1], (len(STREAM),"@",{"@":[0,BASE]}))
self.assertEqual(self.view(), INITIAL)
'''),
    (3, "rollback", "paper", "A later archive write fault rolls back the full page, including progress flags.", '''
self.paper("B")
self.paper("C")
self.sql("create trigger jam before insert on journal when new.member='C' "
         "begin select raise(abort,'archive unavailable'); end")
with self.assertRaises(sqlite3.DatabaseError):
    self.migrate()
self.assertEqual(self.sql("select sum(imported) from paper").fetchone()[0], 0)
self.assertEqual(self.sql("select count(*) from journal").fetchone()[0], 0)
self.sql("drop trigger jam")
self.assertEqual(self.migrate(),2)
'''),
    (3, "proposal", "draft", "The unsigned proposal has no force on regional accounts.", '''
self.assertEqual(self.series(member="R-7"), INITIAL)
'''),
    (4, "exception", "approval", "Only the exact regional prefix changes portal results, preserving terminal totals.", '''
self.assertEqual(self.series(member="R-7"), REVISED)
self.assertEqual(self.view("R-7",1), INITIAL["value"])
self.assertEqual(self.series(member="r-7"), INITIAL)
self.assertEqual(self.series(member="R7"), INITIAL)
'''),
    (4, "history", "approval", "Regional treatment applies through recording cutoffs, archive and corrections.", '''
self.paper("R-4")
self.migrate()
for i, event in enumerate(STREAM[1:]):
    self.send(str(i),i+1,event,"R-4")
count = len(STREAM)
self.edit({"@":None},count,member="R-4")
before = self.journal("R-4")
self.assertEqual(self.view("R-4",2,count), REVISED)
self.assertEqual(self.view("R-4",1,count), INITIAL["value"])
self.assertEqual(self.journal("R-4"), before)
'''),
]
