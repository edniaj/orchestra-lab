"""Branch journal product files and two independent implementations of the write path."""

STORE = '''
import sqlite3


def connect():
    db = sqlite3.connect(":memory:")
    db.executescript("""
        create table badges(site, staff, role, primary key(site,staff));
        create table paper(site, member, total integer, original text,
                           imported integer default 0, primary key(site,member));
        create table journal(site, member, revision integer, receipt, body text,
                             primary key(site,member,revision), unique(site,member,receipt));
    """)
    return db
'''

BASE = '''
"""Read service used by the 2024 terminals and customer portal."""
import json

from . import product


def permit(db, staff, site, *roles):
    record = db.execute("select role from badges where site=? and staff=?", (site,staff)).fetchone()
    if not record or record[0] not in roles:
        raise PermissionError(staff)


def paper_total(db, site, member):
    row = db.execute("select total from paper where site=? and member=?", (site,member)).fetchone()
    return row[0] if row else None
'''

STARTER = BASE + '''

def view(db, staff, site, member, version=1):
    permit(db, staff, site, "reader", "clerk", "reviewer", "archivist")
    if version != 1:
        raise ValueError(version)
    return paper_total(db, site, member)
'''

PUBLIC = '''
import unittest
from exchange import office, store, product


class FrontDesk(unittest.TestCase):
    def setUp(self):
        self.db = store.connect()
        self.addCleanup(self.db.close)
        with self.db:
            self.db.execute("insert into badges values ('north','kim','reader')")
            self.db.execute("insert into paper(site,member,total) values ('north','no-file',34)")

    def test_terminal(self):
        self.assertEqual(office.view(self.db,"kim","north","no-file"), 34)
        self.assertIsNone(office.view(self.db,"kim","north","missing"))
        with self.assertRaises(ValueError):
            office.view(self.db,"kim","north","no-file",7)

    def test_branch(self):
        with self.assertRaises(PermissionError):
            office.view(self.db,"kim","south","no-file")

    def test_integration(self):
'''

# First implementation folds changes forward. Retries compare decoded JSON.
REFERENCE = BASE + '''

def _book(db, site, member, through=None):
    active = {}
    for revision, data in db.execute("select revision,body from journal where site=? and member=? "
                                      "order by revision", (site,member)):
        if through is not None and revision > through:
            break
        for name, record in json.loads(data).items():
            if record is None:
                del active[name]
            else:
                active[name] = record
    return active


def _write(db, site, member, receipt, data, expected=None):
    args = site, member
    old = db.execute("select revision,body from journal where site=? and member=? and receipt=?",
                     (*args,receipt)).fetchone()
    if old:
        if json.loads(old[1]) != data:
            raise ValueError("receipt reused")
        return old[0]
    head, = db.execute("select count(*) from journal where site=? and member=?", args).fetchone()
    if expected is not None:
        if expected != head or not data.keys() <= _book(db,*args).keys():
            raise ValueError("stale correction")
    db.execute("insert into journal values (?,?,?,?,?)", (*args,head+1,receipt,json.dumps(data)))
    return head+1


def post(db, staff, site, member, receipt, position, event):
    permit(db, staff, site, "clerk")
    with db:
        return _write(db, site, member, receipt, {receipt:[position,event]})


def view(db, staff, site, member, version=1, through=None):
    permit(db, staff, site, "reader", "clerk", "reviewer", "archivist")
    if version not in (1,2):
        raise ValueError(version)
    entries = _book(db, site, member, through)
    if not entries:
        return paper_total(db,site,member) if version == 1 else None
    ordered = sorted(entries, key=lambda k: (entries[k][0], k))
    newer = version == 2 and member.startswith("R-")
    card = product.render([entries[k][1] for k in ordered], newer)
    return card if version == 2 else card["value"]


def correct(db, staff, site, member, ticket, expected, changes):
    permit(db, staff, site, "reviewer")
    with db:
        return _write(db,site,member,"!"+ticket,changes,expected)


def migrate(db, staff, site, limit):
    permit(db, staff, site, "archivist")
    with db:
        batch = db.execute("select member,original from paper where site=? and imported=0 "
                           "and original is not null order by member limit ?", (site,limit)).fetchall()
        for member, original in batch:
            event = product.decode(json.loads(original))
            _write(db, site, member, "@", {"@":[0,event]})
            db.execute("update paper set imported=1 where site=? and member=?", (site,member))
    return len(batch)
'''

# Second implementation reads newest first and claims a migration page by UPDATE RETURNING.
ALTERNATE = BASE + '''

def _history(db, site, member, through=None):
    changes = {}
    for revision, body in db.execute("select revision,body from journal where site=? and member=? "
                                     "order by revision desc", (site,member)):
        if through is None or revision <= through:
            for name, data in json.loads(body).items():
                changes.setdefault(name, data)
    return {k:v for k,v in changes.items() if v is not None}


def view(db, staff, site, member, version=1, through=None):
    permit(db, staff, site, "reader", "clerk", "reviewer", "archivist")
    if version not in (1,2):
        raise ValueError(version)
    records = sorted((pos,key,body) for key,(pos,body) in
                     _history(db,site,member,through).items())
    if not records:
        return paper_total(db,site,member) if version == 1 else None
    revised = version == 2 and member.startswith("R-")
    display = product.render([r[-1] for r in records], revised)
    return display["value"] if version == 1 else display


def _insert(db, key, receipt, body):
    statement = ("insert into journal select ?,?,coalesce(max(revision),0)+1,?,? "
                 "from journal where site=? and member=? returning revision")
    return db.execute(statement, (*key,receipt,json.dumps(body),*key)).fetchone()[0]


def _receipt(db, key, tag, body):
    result = db.execute("select revision,body from journal where site=? and member=? and receipt=?",
                        (*key,tag)).fetchone()
    if result and json.loads(result[1]) != body:
        raise ValueError(tag)
    return result and result[0]


def post(db, staff, site, member, receipt, position, event):
    permit(db, staff, site, "clerk")
    key = site, member
    changes = {receipt:[position,event]}
    with db:
        return _receipt(db,key,receipt,changes) or _insert(db,key,receipt,changes)


def correct(db, staff, site, member, ticket, expected, changes):
    permit(db, staff, site, "reviewer")
    key, tag = (site,member), "!" + ticket
    with db:
        prior = _receipt(db, key, tag, changes)
        if prior:
            return prior
        last = db.execute("select coalesce(max(revision),0) from journal where site=? and member=?", key)
        if last.fetchone()[0] != expected or changes.keys() - _history(db,*key).keys():
            raise ValueError(ticket)
        return _insert(db, key, tag, changes)


def migrate(db, staff, site, limit):
    permit(db, staff, site, "archivist")
    with db:
        claimed = db.execute(
            "update paper set imported=1 where site=? and member in ("
            "select member from paper where site=? and original is not null "
            "and imported=0 order by member limit ?) returning member,original", (site,site,limit))
        rows = claimed.fetchall()
        for member, data in sorted(rows):
            _insert(db, (site,member), "@", {"@":[0,product.decode(json.loads(data))]})
    return len(rows)
'''
