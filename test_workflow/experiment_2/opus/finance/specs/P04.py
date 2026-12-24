"""Cooperative settlement. The partner desk uses the existing finance relay."""
title = 'Cooperative settlement after amended mandates'
briefs = [
    'Bring the cooperative desk online. The existing receipts still matter. Settle each new mandate through the partner relay and expose the posted member balances.',
    'A bank outage scrambled the order of settlement instructions. Handle the adjustments and voids in the incident record without losing the previous statements.',
    'The old gateway has come back. Recover its mandates safely, including interrupted transfers and duplicate envelopes. Keep the live relay working.',
    'The committee has signed its actual decision. Apply it to live and recovered mandates and correct eligible historical statements without rewriting the original close.',
]
draft = 'Unapproved. Double the allocation of every sponsor and send leftover cents to the first name in file order. The current allocation rules still apply.'
opening = """
A mandate opens with op=open and the plan name. The cents field is the integer
deposit. A member row in members is [code, weight, cap, sponsor]. Codes are
distinct uppercase strings. Weight is a positive integer. The ceiling cap is
a nonnegative integer number of cents. Sponsor is a boolean used for reporting.
Reject duplicate codes, negative funding, or funding beyond combined capacity
with ValueError. Member codes alone are the balance buckets.

Split the deposit proportionally by weight. Whenever any exact share exceeds
its cap, pay that member its cap, remove it and recalculate the shares of the
remaining pool. Never round during this process. Once all shares fit, allocate
whole cents downwards then award unallocated cents by descending fractional
remainder, breaking ties by ascending code. The small pocket may not be
overdrawn. An empty deposit has no lines. Use the currency adapter supplied
with the desk when decoding major units from old statements.
"""
book = dict(op='open', plan='cooperative', cents=250,
            members=[['C',1,80,False],['A',3,90,False],['B',1,100,True]])
original = {'A':90,'B':80,'C':80}
incident = """
A bank adjustment has op=draw, key (a bank identifier), when (a positive
integer business instant) and cents (a positive integer withdrawal). A
temporary limit instruction has op=limit, key, when, member (member code)
and cap (nonnegative integer cents). Replace that cap from its instant
onwards, including for the full recalculation of any remaining funds.
An instruction with op=void and key erases a single earlier, still active
draw or limit by that key. A used key can never be issued again in the
same company and reference. Other references may reuse it. No key on a void
is new. Void takes effect on receipt with no timestamp.

Each posting must replay all still active instructions from the opening
ordered by (when, key), with ascending lexicographic keys. The deposit falls
by each draw. Recalculate the whole outstanding pool, splitting it under
current limits. There is no extra bucket for draws. Each intermediate state
must be feasible, even when the final state would fit. Any unknown member,
invalid amount, repeated key, unmatched void, overdraft or capacity breach
means ValueError. Keep that ticket waiting and do not consume its key.
"""
action = dict(op='draw',when=20,key='D1',cents=93)
after = {'A':90,'B':34,'C':33}
format = """
UTF-8 envelopes have the form plan|deposit|code:weight:limit:flag|... .
Deposit and limit use major units. Multiply by 100 and round each amount
to the nearest integer cent using the desk's half-even currency rule.
Flag Y denotes a sponsor and N denotes an ordinary member. Preserve member
order and restore an open object exactly as the May feed defines it.
"""
packed = 'cooperative|2.505|C:1:0.805:N|A:3:0.895:N|B:1:1.005:Y'
signed = """
Supersedes the April proposal. Only a cooperative mandate with at least three
members whose OPENING caps are strictly positive gets sponsor priority.
Each sponsor's weight is doubled before the split on such a mandate.
A later limit does not change eligibility. Keep all tie breaks, ordinary plans,
and validation rules. Recompute outstanding balances on the entire active
history. Controllers process references in ascending order.
"""
final_open = {'A':90,'B':100,'C':60}
final = {'A':79,'B':52,'C':26}
source = '''
from .erp import decimal, money

def amount(value):
    return int(money(decimal(value) * 100, 1))
'''
probe = "source.amount('1.005')"
expected = 100
policy = '''
from fractions import Fraction
from .source import amount

SIGNED = __SIGNED__
ADJUST = __ADJUST__

def decode(packed):
    plan, deposit, *items = packed.split('|')
    members = []
    for raw in items:
        code, weight, limit, flag = raw.split(':')
        members.append([code, int(weight), amount(limit), flag == 'Y'])
    return dict(op='open', plan=plan, cents=amount(deposit), members=members)

def split(total, weights, limits):
    if total < 0 or sum(limits.values()) < total:
        raise ValueError
    live = set(weights)
    out = {}
    while total:
        s = sum(weights[k] for k in live)
        fixed = {k for k in live if total * weights[k] > limits[k] * s}
        if fixed:
            for k in fixed:
                out[k] = limits[k]
                total -= limits[k]
            live -= fixed
            continue
        exact = {k: Fraction(total * weights[k], s) for k in live}
        order = sorted(live, key=lambda k: (-(exact[k] % 1), k))
        out.update({k: int(exact[k]) for k in live})
        for k in order[:total-sum(out[k] for k in live)]:
            out[k] += 1
        break
    return {k:v for k,v in out.items() if v}

def calculate(stream):
    if not stream or stream[0].get('op') != 'open':
        raise ValueError
    first = stream[0]
    total, rows = first['cents'], first['members']
    limits = {k:c for k,w,c,f in rows}
    if len(limits) != len(rows) or any(w <= 0 or c < 0 for k,w,c,f in rows):
        raise ValueError
    priority = SIGNED and first['plan'] == 'cooperative' and sum(c > 0 for c in limits.values()) >= 3
    weights = {k:w * (2 if priority and f else 1) for k,w,c,f in rows}
    active = {}
    used = set()
    for row in stream[1:]:
        op = row.get('op')
        if not ADJUST or op not in ('draw','limit','void'):
            raise ValueError
        key = row['key']
        if op == 'void':
            if key not in active:
                raise ValueError
            del active[key]
        else:
            if key in used or row['when'] <= 0:
                raise ValueError
            used.add(key)
            active[key] = row
    out = split(total, weights, limits)
    for row in sorted(active.values(), key=lambda r:(r['when'],r['key'])):
        if row['op'] == 'draw':
            if row['cents'] <= 0:
                raise ValueError
            total -= row['cents']
        else:
            if row['member'] not in limits or row['cap'] < 0:
                raise ValueError
            limits[row['member']] = row['cap']
        out = split(total, weights, limits)
    return out
'''
alternate = [
    ('fixed = {k for k in live if total * weights[k] > limits[k] * s}',
     'fixed = set(sorted(k for k in live if Fraction(total * weights[k], s) > limits[k])[:1])'),
    ('order = sorted(live, key=lambda k: (-(exact[k] % 1), k))',
     'order = sorted(sorted(live), key=lambda k: (total*weights[k]) % s, reverse=True)'),
]
corruption = ("key=lambda r:(r['when'],r['key'])", "key=lambda r:(r['when'],)", 'test_2_backfill')
tests = [
    (1,'ties','opening','Break equal fractional remainders by code after excluding saturated members.',"""
        self.post(body=dict(OTHER, cents=5, members=[['C',2,99,False],['B',2,99,False],['A',9,2,False]]))
        self.assertEqual(self.read(), {'A':2,'B':2,'C':1})
        for index, invalid in enumerate([dict(OTHER,cents=271),dict(OTHER,members=OTHER['members']*2)]):
            with self.assertRaises(ValueError):
                self.post('bad'+str(index),invalid,'b')
    """),
    (2,'backfill','incident','Respect key order at one instant and validate every prefix.',"""
        self.post()
        self.post('first',ACTION)
        self.post('cap',dict(op='limit',when=20,key='Z',member='A',cap=10))
        self.assertEqual(self.read(),{'A':10,'B':74,'C':73})
        with self.assertRaises(ValueError):
            self.post('early',dict(op='limit',when=20,key='A',member='A',cap=15))
        self.assertEqual(self.status('early'),('waiting',))
        self.post('later',dict(op='limit',when=20,key='Y',member='A',cap=50))
        self.assertEqual(self.read(),{'A':10,'B':74,'C':73})
        self.assertEqual(self.amounts('later'),[])
    """),
    (2,'undo','incident','Voids recheck remaining limits, reject reuse and preserve history.',"""
        self.post()
        self.post('draw',ACTION)
        seq = self.events()[-1][0]
        self.post('cap',dict(op='limit',when=30,key='X',member='B',cap=0))
        self.assertEqual(self.read(),{'A':90,'C':67})
        void = dict(op='void',key='D1')
        with self.assertRaises(ValueError):
            self.post('invalid',void)
        self.post('remove',dict(op='void',key='X'))
        self.assertEqual(api.run(self.db,'A','invalid'),'done')
        self.assertEqual(self.read(),ORIGINAL)
        self.assertEqual(self.read(through=seq),AFTER)
        for i, bad in enumerate([ACTION,void]):
            with self.assertRaises(ValueError):
                self.post('bad'+str(i),bad)
    """),
    (4,'eligibility','signed','An amended cap cannot disqualify an existing mandate.',"""
        self.post(body=BOOK)
        self.post('draw',dict(ACTION,cents=200))
        self.post('cap',dict(op='limit',when=31,key='X',member='C',cap=0))
        self.assertEqual(self.read(),{'A':30,'B':20})
        self.post('short',dict(BOOK,cents=50,members=BOOK['members'][1:]),'b')
        self.assertEqual(self.read('b'),{'A':38,'B':12})
    """),
    (4,'before_close','cutover','A first new transfer repairs the balance prior to the bulk pass.',"""
        self.imported()
        seq = self.events()[-1][0]
        self.post('late', dict(op='void',key='D1'))
        self.assertEqual(self.read(),OPEN)
        self.assertEqual(self.read(through=seq),AFTER)
        self.assertEqual(api.restate(self.db,'lin','A'),0)
    """),
]
