"""Plant terminal and two delivery paths. Only the selected starter is released."""

STORE = '''
"""SQLite transport shared with the off-line plant terminals."""
import sqlite3


def connect():
    db = sqlite3.connect(':memory:')
    db.executescript("""
        create table grants(user, plant, role, primary key(user,plant));
        create table current(plant, ticket, edition integer, payload, card,
                             primary key(plant,ticket));
        create table print_log(id integer primary key, plant, ticket, edition integer, card);
        create table inbox(id integer primary key, plant, ticket, edition integer, payload);
        create table folio(plant, ticket, image, copied integer default 0,
                           primary key(plant,ticket));
        create table signatures(plant primary key);
    """)
    return db
'''

READER = '''
import json

from . import floor


def permit(db, user, plant, *roles):
    row = db.execute('select role from grants where user=? and plant=?',
                     (user, plant)).fetchone()
    if not row or row[0] not in roles:
        raise PermissionError(user)


def view(db, user, plant, ticket, version=1):
    permit(db, user, plant, 'desk', 'audit', 'chief')
    row = db.execute('select card from current where plant=? and ticket=?',
                     (plant, ticket)).fetchone()
    if not row:
        return None
    card = json.loads(row[0])
    if version == 1:
        return dict(ticket=ticket, label=card['label'])
    if version != 2:
        raise ValueError(version)
    return card
'''

START = READER + '''

def post(db, user, plant, ticket, edition, payload):
    permit(db, user, plant, 'desk')
    card = floor.preview(payload)
    with db:
        db.execute("insert or replace into current values (?,?,?,?,?)",
                   (plant, ticket, edition, json.dumps(payload), json.dumps(card)))
    return card
'''

REFERENCE = READER + '''

def _save(db, plant, ticket, edition, payload, correction=False):
    existing = db.execute('select edition, payload, card from current '
                          'where plant=? and ticket=?', (plant, ticket)).fetchone()
    if existing and not correction and existing[0] >= edition:
        if existing[0] == edition and json.loads(existing[1]) != payload:
            raise ValueError('conflicting version')
        return json.loads(existing[2])
    signed = db.execute('select 1 from signatures where plant=?', (plant,)).fetchone()
    card = floor.evaluate(payload, bool(signed))
    if correction and json.loads(existing[2]) == card:
        return card
    wire = json.dumps(card)
    db.execute('insert or replace into current values (?,?,?,?,?)',
               (plant, ticket, edition, json.dumps(payload), wire))
    db.execute('insert into print_log(plant, ticket, edition, card) values (?,?,?,?)',
               (plant, ticket, edition, wire))
    return card


def post(db, user, plant, ticket, edition, payload):
    permit(db, user, plant, 'desk')
    with db:
        return _save(db, plant, ticket, edition, payload)


def drain(db, user, plant, limit):
    permit(db, user, plant, 'relay')
    rows = db.execute('select id, ticket, edition, payload from inbox '
                      'where plant=? order by id limit ?', (plant, limit)).fetchall()
    for number, ticket, edition, payload in rows:
        with db:
            _save(db, plant, ticket, edition, json.loads(payload))
            db.execute('delete from inbox where id=?', (number,))
    return len(rows)


def restore(db, user, plant, limit):
    permit(db, user, plant, 'chief')
    records = db.execute('select ticket, image from folio '
                         'where plant=? and copied=0 order by ticket limit ?',
                         (plant, limit)).fetchall()
    for ticket, image in records:
        with db:
            if not db.execute('select 1 from current where plant=? and ticket=?',
                              (plant, ticket)).fetchone():
                _save(db, plant, ticket, 0, floor.decode(json.loads(image)))
            db.execute('update folio set copied=1 where plant=? and ticket=?', (plant, ticket))
    return len(records)


def sign(db, user, plant):
    permit(db, user, plant, 'chief')
    with db:
        if db.execute('insert or ignore into signatures values (?)', (plant,)).rowcount:
            records = db.execute('select ticket, edition, payload from current '
                                 'where plant=? order by ticket', (plant,)).fetchall()
            for ticket, edition, payload in records:
                if payload is not None:
                    _save(db, plant, ticket, edition, json.loads(payload), correction=True)
'''

ALTERNATE = READER + '''

def _compute(db, plant, body):
    activated, = db.execute('select count(*) from signatures where plant=?',
                            (plant,)).fetchone()
    return floor.evaluate(body, activated == 1)


def _emit(db, plant, ticket):
    db.execute('insert into print_log (plant,ticket,edition,card) '
               'select plant,ticket,edition,card from current where plant=? and ticket=?',
               (plant, ticket))


def _receive(db, plant, ticket, edition, payload):
    args = plant, ticket
    old = db.execute('select edition,payload,card from current '
                     'where plant=? and ticket=?', args).fetchone()
    if old and edition == old[0] and json.loads(old[1]) != payload:
        raise ValueError('edition collision')
    if not old or edition > old[0]:
        card = _compute(db, plant, payload)
        db.execute('insert into current values (?,?,?,?,?) on conflict(plant,ticket) '
                   'do update set edition=excluded.edition,payload=excluded.payload,'
                   'card=excluded.card', (*args, edition, json.dumps(payload), json.dumps(card)))
        _emit(db, plant, ticket)
        return card
    return json.loads(old[2])


def post(db, user, plant, ticket, edition, payload):
    permit(db, user, plant, 'desk')
    with db:
        return _receive(db, plant, ticket, edition, payload)


def drain(db, user, plant, limit):
    permit(db, user, plant, 'relay')
    for position in range(limit):
        with db:
            msg = db.execute('delete from inbox where id=('
                             'select min(id) from inbox where plant=?) '
                             'returning ticket,edition,payload', (plant,)).fetchone()
            if msg is None:
                return position
            _receive(db, plant, msg[0], msg[1], json.loads(msg[2]))
    return limit


def restore(db, user, plant, limit):
    permit(db, user, plant, 'chief')
    for position in range(limit):
        with db:
            page = db.execute('update folio set copied=1 where plant=? and ticket=('
                              'select min(ticket) from folio where plant=? and copied=0) '
                              'returning ticket,image', (plant, plant)).fetchone()
            if not page:
                return position
            ticket, content = page
            if not db.execute('select count(*) from current where plant=? and ticket=?',
                              (plant, ticket)).fetchone()[0]:
                _receive(db, plant, ticket, 0, floor.decode(json.loads(content)))
    return limit


def sign(db, user, plant):
    permit(db, user, plant, 'chief')
    with db:
        db.execute('insert or ignore into signatures values(?)', (plant,))
        for ticket, body, old in db.execute(
                'select ticket,payload,card from current where plant=? '
                'and payload is not null order by ticket', (plant,)).fetchall():
            new = _compute(db, plant, json.loads(body))
            if new != json.loads(old):
                db.execute('update current set card=? where plant=? and ticket=?',
                           (json.dumps(new), plant, ticket))
                _emit(db, plant, ticket)
'''

PUBLIC = '''
import unittest

from exchange import counter, store


class FloorDisplay(unittest.TestCase):
    def setUp(self):
        self.db = store.connect()
        self.addCleanup(self.db.close)
        with self.db:
            self.db.execute("insert into grants values ('kim', 'west', 'audit')")
            self.db.execute("insert into current values ('west', 'W-9', 0, NULL, ?)",
                            ('{"label": 21, "old": true}',))

    def test_paper_copy(self):
        self.assertEqual(counter.view(self.db, 'kim', 'west', 'W-9'),
                         dict(ticket='W-9', label=21))
        self.assertEqual(counter.view(self.db, 'kim', 'west', 'W-9', 2),
                         dict(label=21, old=True))

    def test_missing_ticket(self):
        self.assertIsNone(counter.view(self.db, 'kim', 'west', 'gone'))

    def test_badge(self):
        with self.assertRaises(PermissionError):
            counter.view(self.db, 'kim', 'east', 'W-9')
        with self.assertRaises(ValueError):
            counter.view(self.db, 'kim', 'west', 'W-9', 9)
'''

