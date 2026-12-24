title = 'Cold room dispatch and minimum shelf life'
briefs = [
    'Fix the cold room pick cards. The regular run keeps taking stock promised to named lots.',
    'Bring the scanners back online. Some trays were counted twice during the outage.',
    'Recover the paper dispatches from the cooler before we retire that terminal.',
    'Apply the signed shelf concession to the old cards and new collections.',
]

preview = '''
from exchange.erp import quantity


def preview(payload):
    grams = sum(quantity(row[1], row[2], 'g') for row in payload['orders'])
    return {'label': int(grams)}
'''
public = '''
    def test_scale(self):
        from exchange.floor import preview
        self.assertEqual(preview({'orders': [['A', 1, 'kg', None]]}), {'label': 1000})
'''
draft = '''
Dispatch proposed allowing every order to use stock up to and including
its expiry day. Quality control withheld approval. Keep the two-day buffer
for all orders until a signed amendment takes effect.
'''
spec = '''
Each pick wave carries a ship day (integer day in our stock year), route,
orders and lots for one chilled product. Values convert to whole grams.
Orders are [order, amount, unit, required_lot_or_null] in customer order.
Slots are [bin, lot, expiry_day, on_hand, unit, reserved_grams, status].
A bin and lot identify a slot. Only clear slots expiring at least two days
after ship day may be picked. Subtract reservations per slot with a zero floor.

The stock_lot extension to Move.assign_try gives named lots first claim.
Within named and then open orders keep customer order. Never substitute for
a named lot. For each order match stock.move.Move.pick_product with one-gram
rounding, non-consumable product, and slots ordered by expiry, lot then bin
ascending. Carry balances between orders. Issue partial picks when necessary.

Readers expect {label: total grams picked, picks: [[order,bin,lot,grams],...],
short: [[order,unfilled_grams],...]}. Keep pick and shortage entries in
assignment order and omit zero lines.
'''
example = dict(day=10, route='local', orders=[['R',500,'g',None], ['B',1,'kg','AX']],
               slots=[['B1','AX',14,1,'kg',100,'clear']])
incident = '''
A scale was replaced at bin C. New frames may have an eighth slot field,
a nonnegative reading number, default zero. Reduce by (bin,lot), keeping
the highest number before any quality checks. Identical readings can repeat.
Conflicting contents at the highest number raise ValueError. A newer hold
therefore hides an older clear reading. This applies to desk and relay.
'''
format = '''
shipment is [day, local_flag]. Convert 1 to route local and 0 to linehaul.
requests are [id, grams, lot] with an empty string meaning open. A crate is
[lot, bin, grams, reserved_grams, expiry_day, held]. held is a boolean mapping
to hold or clear. All quantities are already in grams. Retain named priority.
'''
approval = '''
Only route local gains one day. Expiry must still be strictly after ship day.
The original two-day buffer still covers linehaul, and holds always stand.
'''
reference = '''
from types import SimpleNamespace as Record
from trytond.modules.stock.move import Move


def evaluate(p, signed):
    day = p['day'] + (1 if signed and p['route'] == 'local' else 2)
    observations = {}
    for b, lot, end, q, u, held, status, *revision in p['slots']:
        seq = revision[0] if revision else 0
        observations.setdefault((b, lot), {}).setdefault(seq, set()).add(
            (end, q, u, held, status))
    stock = {}
    for (b, lot), history in observations.items():
        latest = history[max(history)]
        if len(latest) != 1:
            raise ValueError('duplicate scale number')
        end, q, u, held, status = next(iter(latest))
        if end >= day and status == 'clear':
            stock[end, lot, b] = max(0, int(quantity(q, u, 'g')) - held)
    picks, short = [], []
    for order, amount, unit, named in sorted(p['orders'], key=lambda r: r[3] is None):
        move = Record(quantity=int(quantity(amount, unit, 'g')),
                      product=Record(consumable=False), unit=Record(rounding=1))
        slots = [(key, stock[key]) for key in sorted(stock)
                 if named is None or key[1] == named]
        left = move.quantity
        for key, taken in Move.pick_product(move, slots):
            stock[key] -= taken
            left -= taken
            picks.append([order, key[2], key[1], taken])
        if left:
            short.append([order, left])
    return dict(label=sum(r[3] for r in picks), picks=picks, short=short)


def decode(page):
    day, flag = page['shipment']
    return dict(day=day, route='local' if flag else 'linehaul',
                orders=[[i,q,'g',lot or None] for i,q,lot in page['requests']],
                slots=[[b,l,d,q,'g',h,'hold' if stop else 'clear']
                       for l,b,q,h,d,stop in page['crates']])
'''
alternate = '''
from itertools import groupby


def evaluate(p, signed):
    stock = []
    key = lambda row: row[:2]
    for _, group in groupby(sorted(p['slots'], key=key), key):
        readings = sorted([tuple(r + ([0] if len(r) == 7 else [])) for r in group],
                          key=lambda r: -r[-1])
        b, lot, expiry, weight, unit, held, state, n = readings[0]
        if any(r[-1] == n and r != readings[0] for r in readings):
            raise ValueError('scale')
        threshold = 2 - int(signed and p['route'] == 'local')
        if state == 'clear' and expiry - p['day'] >= threshold:
            stock.append([expiry, lot, b, int(quantity(weight, unit, 'g')) - held])
    stock.sort()
    card = dict(label=0, picks=[], short=[])
    for open_order in (False, True):
        for oid, weight, unit, assigned in p['orders']:
            if (assigned is None) != open_order:
                continue
            need = int(quantity(weight, unit, 'g'))
            for slot in stock:
                if assigned and slot[1] != assigned:
                    continue
                n = min(need, slot[3])
                if n > 0:
                    slot[3] -= n
                    need -= n
                    card['label'] += n
                    card['picks'].append([oid, slot[2], slot[1], n])
            if need:
                card['short'].append([oid, need])
    return card


def decode(page):
    data = {'day': page['shipment'][0], 'route': ['linehaul','local'][page['shipment'][1]],
            'orders': [], 'slots': []}
    for o, grams, code in page['requests']:
        data['orders'].append([o, grams, 'g', code or None])
    for row in page['crates']:
        data['slots'].append([row[1], row[0], row[4], row[2], 'g', row[3],
                              'hold' if row[5] else 'clear'])
    return data
'''
fault = ("key=lambda r: r[3] is None", "key=lambda r: False")
samples = '''
BASE = dict(day=20, route='local', orders=[['A',1,'kg',None],['Z',550,'g','J']],
            slots=[['k','J',22,1,'kg',200,'clear'],['s','P',21,400,'g',0,'clear'],
                   ['c','M',25,200,'g',20,'clear']])
TWIN = dict(BASE, route='linehaul')
FIRST = PEER = dict(label=980, picks=[['Z','k','J',550],['A','k','J',250],['A','c','M',180]],
                    short=[['A',570]])
REVISED = dict(label=1380, picks=[['Z','k','J',550],['A','s','P',400],['A','k','J',250],
                                  ['A','c','M',180]],short=[['A',170]])
SECOND = dict(BASE,slots=[['k','J',22,1,'kg',0,'hold',5],*BASE['slots']])
LATER = dict(label=180,picks=[['A','c','M',180]],short=[['Z',550],['A',820]])
ARCHIVE = dict(shipment=[20,1],requests=[['A',1000,''],['Z',550,'J']],
               crates=[['J','k',1000,200,22,False],['P','s',400,0,21,False],['M','c',200,20,25,False]])
'''
checks = [
    (1,'priority','spec','Pinned orders consume only their requested lot before ordinary dispatch.', '''
p = dict(BASE, orders=[['W',75,'g',None],['Z',1,'kg','J'],['Y',20,'g','X']])
self.assertEqual(self.put(p),dict(label=875,short=[['Z',200],['Y',20]],
                                  picks=[['Z','k','J',800],['W','c','M',75]]))
'''),
    (1,'bins','spec','Lexical tie break and expiry take precedence over scan order and capacity.', '''
p = dict(BASE, orders=[['W',210,'g',None]],slots=[
    ['a','Z',23,300,'g',0,'clear'],['z','Z',22,100,'g',0,'clear'],
    ['m','J',22,100,'g',0,'clear'],['a','J',22,100,'g',35,'clear'],
    ['a','A',22,90,'g',100,'clear']])
self.assertEqual(self.put(p),dict(label=210,short=[],picks=[
    ['W','a','J',65],['W','m','J',100],['W','z','Z',45]]))
'''),
    (1,'scale','wire','A volume measurement cannot be silently treated as weight.', '''
with self.assertRaises(ValueError):
    self.put(dict(BASE,orders=[['A',1,'l',None]]))
self.assertEqual(self.prints(),[])
self.assertEqual(self.put(BASE), FIRST)
'''),
    (2,'highest','incident','A later hold overrides clear scans even if the hold arrives first.', '''
self.assertEqual(self.put(dict(SECOND, slots=SECOND['slots']*2)),LATER)
'''),
    (2,'split_brain','incident','Refuse two different winning observations for the same tray.', '''
with self.assertRaises(ValueError):
    self.put(dict(SECOND, slots=SECOND['slots']+[['k','J',22,1,'kg',0,'clear',5]]))
self.assertEqual(self.prints(),[])
'''),
    (4,'expiry','approval','Same-day expiry and active holds remain blocked on a signed local route.', '''
self.signed()
p = dict(BASE, slots=[['x','J',20,2,'kg',0,'clear'],['y','J',30,2,'kg',0,'hold']])
self.assertEqual(self.put(p),dict(label=0,picks=[],short=[['Z',550],['A',1000]]))
'''),
]

