"""Private controls. One memoized search and one acceptance-mask solver."""

COMMON = '''
def length(q, u):
    mm = quantity(q, u, 'mm')
    if mm <= 0 or mm != int(mm):
        raise ValueError('whole positive mm required')
    return int(mm)


def pieces(body):
    return [(part, length(q, u)) for part, q, u in body['pieces']]


def plan(rows, reels, signed):
    cap = {r:length(n,u)-trim for r, g, n, u, trim, kind, state in reels}
    free = cap.copy()
    grade = {r:g for r,g,*_ in reels}
    returned = {r for r,_,_,_,_,kind,_ in reels if kind == 'return'}
    clear = {r for r,*_,state in reels if state == 'clear'}
    cards, jobs = {}, []
    for t in sorted(rows, key=lambda k:(rows[k][1]['priority'],k)):
        edition, body, old = rows[t]
        parts = pieces(body)
        if old and old['state'] == 'sealed':
            for _, reel, n in old['cuts']:
                if grade.get(reel) != body['grade']:
                    raise ValueError('wrong reel')
                free[reel] -= n + 2
                if free[reel] < 0:
                    raise ValueError('fixed cuts exceed capacity')
            cards[t] = old
        elif not parts:
            cards[t] = dict(label=0,state='void',cuts=[])
        else:
            options = sorted(r for r in clear if grade[r] == body['grade'] and
                             (r not in returned or (signed and body['service'] == 'repair')))
            jobs.append((t, parts, options))
    missed, order = solve(jobs, cap, free, returned)
    assigned = iter(order)
    for (t, parts, _), skipped in zip(jobs, missed):
        if skipped:
            cards[t] = dict(label=0,state='waiting',cuts=[])
        else:
            cuts = [[part,next(assigned),n] for part,n in parts]
            cards[t] = dict(label=sum(n for _,n in parts),state='ready',cuts=cuts)
    return cards


def decode(page):
    grade, priority, dept = page['head']
    body = dict(grade=grade,priority=priority,service='repair' if dept=='R' else 'build',
                pieces=[[k,n,'cm'] for k,n in page['lines']])
    card = None
    if page['fixed']:
        fixed = page['fixed']
        if set(fixed) != {p for p,_ in page['lines']}:
            raise ValueError('partial lock')
        cuts = [[k,fixed[k],n] for k,n in pieces(body)]
        card = dict(label=sum(row[-1] for row in cuts),state='sealed',cuts=cuts)
    return body, card
'''

DP = '''
from functools import lru_cache


def solve(jobs, cap, free, returned):
    names = sorted(cap)
    index = {r:i for i,r in enumerate(names)}

    @lru_cache(None)
    def best(i, left):
        if i == len(jobs):
            used = [r for r,n in zip(names,left) if cap[r] != n]
            if any(0 < left[index[r]] < 20 and left[index[r]] < free[r] for r in returned):
                return None
            return (), len(used), sum(cap[r] for r in used), ()
        _, parts, options = jobs[i]
        candidates = []

        def place(j, remain, picked):
            if j == len(parts):
                tail = best(i+1, tuple(remain))
                if tail:
                    ranks, count, length, seq = tail
                    candidates.append(((0,)+ranks, count, length, picked+seq))
                return
            need = parts[j][1] + 2
            for r in options:
                slot = index[r]
                if remain[slot] >= need:
                    remain[slot] -= need
                    place(j+1,remain,picked+(r,))
                    remain[slot] += need

        place(0,list(left),())
        if candidates:
            return min(candidates)
        skip = best(i+1,left)
        if skip:
            return ((1,)+skip[0], *skip[1:])
        return None

    chosen = best(0,tuple(free[r] for r in names))
    return chosen[0], chosen[-1]
'''

MASKS = '''
from itertools import product
from collections import Counter


def solve(jobs, cap, free, returned):
    locked = {reel for reel in cap if cap[reel] != free[reel]}
    for misses in product((False,True),repeat=len(jobs)):
        charges, allowed = [], []
        for miss, (_,parts,choices) in zip(misses,jobs):
            if not miss:
                for _,n in parts:
                    charges.append(n+2)
                    allowed.append(choices)
        best = None
        for sequence in product(*allowed):
            use = Counter()
            for reel,debit in zip(sequence,charges):
                use[reel] += debit
            if any(use[k] > free[k] for k in use):
                continue
            if any(0 < free[k]-use[k] < 20 for k in returned.intersection(use)):
                continue
            opened = locked.union(use)
            rating = len(opened), sum(map(cap.get, opened)), sequence
            if best is None or rating < best:
                best = rating
        if best is not None:
            return misses, best[-1]
'''

CONTROLLER = '''
def _sync(db, plant, new=None, seal=None):
    rows = {t:(v,json.loads(body),json.loads(card))
            for t,v,body,card in db.execute(
                'select ticket,edition,payload,card from current where plant=? and payload is not null',
                (plant,))}
    old = {t:r[2] for t,r in rows.items()}
    forced = None
    if new:
        forced, v, body, card = new
        rows[forced] = v,body,card
    if seal is not None:
        if seal not in rows or rows[seal][2]['state'] not in ('ready','sealed'):
            raise ValueError('cannot seal')
        v,body,card = rows[seal]
        if card['state'] == 'sealed':
            return
        rows[seal] = v,body,dict(card,state='sealed')
    reels = list(db.execute('select reel,grade,amount,unit,trim,kind,state from reels where plant=?',
                            (plant,)))
    signed = db.execute('select 1 from signatures where plant=?',(plant,)).fetchone()
    cards = floor.plan(rows, reels, bool(signed))
    persist(db, plant, rows, cards, old, forced)
    return cards.get(forced)


def _post(db, plant, ticket, edition, body):
    row = db.execute('select edition,payload,card from current where plant=? and ticket=?',
                     (plant,ticket)).fetchone()
    if row:
        v, before, card = row
        if v == edition and json.loads(before) != body:
            raise ValueError('version conflict')
        if v >= edition:
            return json.loads(card)
        if json.loads(card)['state'] == 'sealed':
            raise ValueError('already cut')
    return _sync(db,plant,new=(ticket,edition,body,None))


def post(db,user,plant,ticket,edition,payload):
    permit(db,user,plant,'desk')
    with db:
        return _post(db,plant,ticket,edition,payload)


def seal(db,user,plant,ticket):
    permit(db,user,plant,'chief')
    with db:
        _sync(db,plant,seal=ticket)


def _message(db,plant,ticket,edition,payload):
    if not ticket.startswith('@'):
        _post(db,plant,ticket,edition,payload)
        return
    key = plant,ticket[1:]
    stamp, state = db.execute('select stamp,state from reels where plant=? and reel=?',key).fetchone()
    if stamp == edition and state != payload['state']:
        raise ValueError('stamp conflict')
    if edition > stamp:
        db.execute('update reels set state=?,stamp=? where plant=? and reel=?',
                   (payload['state'],edition,*key))
        _sync(db,plant)


def drain(db,user,plant,limit):
    permit(db,user,plant,'relay')
    batch = list(db.execute('select id,ticket,edition,payload from inbox where plant=? '
                            'order by id limit ?', (plant,limit)))
    for i,t,v,p in batch:
        with db:
            _message(db,plant,t,v,json.loads(p))
            db.execute('delete from inbox where id=?',(i,))
    return len(batch)


def restore(db,user,plant,limit):
    permit(db,user,plant,'chief')
    batch = list(db.execute('select ticket,image from folio where plant=? and copied=0 '
                            'order by ticket limit ?', (plant,limit)))
    for ticket,image in batch:
        with db:
            found = db.execute('select 1 from current where plant=? and ticket=?',
                               (plant,ticket)).fetchone()
            if not found:
                body,card = floor.decode(json.loads(image))
                _sync(db,plant,new=(ticket,0,body,card))
            db.execute('update folio set copied=1 where plant=? and ticket=?',(plant,ticket))
    return len(batch)


def sign(db,user,plant):
    permit(db,user,plant,'chief')
    with db:
        if db.execute('insert or ignore into signatures values (?)',(plant,)).rowcount:
            _sync(db,plant)
'''

REPLACE = '''
def persist(db, plant, rows, cards, old, forced):
    for ticket in sorted(cards):
        card = cards[ticket]
        if ticket != forced and card == old.get(ticket):
            continue
        v, body, _ = rows[ticket]
        key = plant,ticket
        db.execute('delete from allocations where plant=? and ticket=?', key)
        db.executemany('insert into allocations values (?,?,?,?,?)',
                       [(*key,*cut) for cut in card['cuts']])
        db.execute('insert or replace into current values (?,?,?,?,?)',
                   (*key,v,json.dumps(body),json.dumps(card)))
        db.execute('insert into print_log(plant,ticket,edition,card) values (?,?,?,?)',
                   (*key,v,json.dumps(card)))
'''

BULK = '''
def persist(db, plant, rows, cards, old, forced):
    db.execute('delete from allocations where plant=?',(plant,))
    db.executemany('insert into allocations values (?,?,?,?,?)',
                   ((plant,key,*cut) for key,c in cards.items() for cut in c['cuts']))
    changed = sorted(t for t in rows if cards[t] != old.get(t) or t == forced)
    db.executemany('insert into current values (?,?,?,?,?) on conflict(plant,ticket) '
                   'do update set payload=excluded.payload,edition=excluded.edition,card=excluded.card',
                   ((plant,k,rows[k][0],json.dumps(rows[k][1]),json.dumps(cards[k])) for k in changed))
    db.executemany('insert into print_log (plant,ticket,edition,card) '
                   'select plant,ticket,edition,card from current where plant=? and ticket=?',
                   ((plant,k) for k in changed))
'''


def solutions(reader, preview):
    def bundle(planner, writer):
        return {'exchange/floor.py': '\n'.join((preview, COMMON, planner)).strip()+'\n',
                'exchange/counter.py': '\n'.join((reader, CONTROLLER, writer)).strip()+'\n'}
    return bundle(DP, REPLACE), bundle(MASKS, BULK)


FAULTS = [
    ('counter', "permit(db,user,plant,'desk')", "permit(db,user,plant,'desk','audit')",
     'test_1_badges'),
    ('floor', 'parts[j][1] + 2', 'parts[j][1]', 'test_1_loss'),
    ('floor', 'return min(candidates)', 'return candidates[0]', 'test_1_repack'),
    ('counter', "        db.execute('insert into print_log", "        db.commit()\n        db.execute('insert into print_log",
     'test_1_atomic'),
    ('counter', 'if edition > stamp:', 'if edition != stamp:', 'test_2_stale'),
    ('floor', "if old and old['state'] == 'sealed':", 'if False:', 'test_2_lock'),
    ('counter', "if not found:", "if True:", 'test_3_newer'),
    ('floor', 'signed and body', 'True and body', 'test_3_deferred'),
    ('floor', '0 < left[index[r]] < 20', '0 < left[index[r]] < 1', 'test_4_joint_tail'),
    ('counter', 'floor.plan(rows, reels, bool(signed))', 'floor.plan(rows, reels, False)',
     'test_4_late'),
]

