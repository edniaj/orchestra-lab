title = 'Cycle count reconciliation across a moving cutoff'
briefs = [
    'Reconcile the freezer count. The team needs usable lost-and-found moves, including the recounts.',
    'The dock sent its late movement book. Reopen the relay and reconcile against the count time.',
    'Convert the old count slips while the auditors still have the originals.',
    'Apply the approved variance waiver, including earlier slips.',
]
preview = '''
from exchange.erp import quantity


def preview(payload):
    return {'label': sum(int(quantity(q,u,'ml')) for _,_,q,u in payload['opening'])}
'''
public = '''
    def test_can_sizes(self):
        from exchange.floor import preview
        self.assertEqual(preview(dict(opening=[['P','A',1,'l'],['P','B',80,'ml']])),
                         {'label': 1080})
'''
draft = '''
Site managers proposed suppressing differences below a litre on ordinary
shelves. Finance retains exact variance accounting until board approval.
'''
spec = '''
Each inventory snapshot has area, cutoff minute, empty policy (keep or zero),
opening balances [product,lot,amount,unit] and scans
[product,lot,attempt,counter,amount,unit]. All volumes resolve to integer ml.
Use the stock_lot inventory grouping of product plus lot. Sum balances.
A scan-only key opens at zero. Each attempt has at most one scan per counter.
Use only the highest attempt per key. More than one distinct measured volume
in that attempt puts the key in review even if a majority agree. A fresh
attempt replaces a disputed attempt. For an unscanned line apply the stock
inventory empty policy. Keep creates no adjustment and zero counts it as empty.

Match stock.inventory.InventoryLine.get_move. A shortage moves from the area
to LOST and an excess goes from LOST to the area. Never post zero movements.
The card has label (sum of absolute ml moved), moves (rows of
[product,lot,from,to,positive_ml]) and review (pairs [product,lot]).
Sort both lists by product then lot. A review creates no move.
'''
example = dict(area='COLD',cutoff=30,empty='keep',opening=[['K','V',2,'l']],
               scans=[['K','V',1,'Jo',1998,'ml']])
incident = '''
The movement book belongs to the same stocktake. Optional moves are
[id,state,planned_minute,effective_minute_or_null,from,to,product,lot,amount,unit].
Deduplicate identical copies by move id. Include only done moves with a real
effective minute no later than cutoff, regardless of plan. Roll the opening
balance forward before comparing to scans. An internal move within the area
nets to zero. Unrelated areas have no effect. A move may introduce a new key.
The book may arrive in a replacement snapshot at either terminal.
'''
format = '''
Legacy headings are [area, minute, erase_empty]. Set empty to zero when
erase_empty is true. lines are [product,lot,opening_ml,physical_ml_or_null].
Null means never scanned and a numeric zero is a real scan. Convert each
physical volume to attempt 1 by clerk paper. The book was already rolled in.
'''
approval = '''
Waive an absolute adjustment up to and including 25 ml only in area DRY
when that lot was actually scanned. Do not waive missing counts, clear
disagreements or net across lots. All other areas remain exact.
'''
reference = '''
from collections import defaultdict


def evaluate(data, signed):
    area = data['area']
    expected = defaultdict(int)
    for product, lot, amount, unit in data['opening']:
        expected[product, lot] += int(quantity(amount, unit, 'ml'))
    seen = set()
    for i, state, _, actual, src, dest, product, lot, amount, unit in data.get('moves', []):
        if i in seen or state != 'done' or actual is None or actual > data['cutoff']:
            continue
        seen.add(i)
        sign = int(dest == area) - int(src == area)
        if sign:
            expected[product, lot] += sign * int(quantity(amount, unit, 'ml'))
    counts = defaultdict(lambda: defaultdict(set))
    for product, lot, attempt, _, amount, unit in data['scans']:
        counts[product, lot][attempt].add(int(quantity(amount, unit, 'ml')))
    moves, review = [], []
    for key in sorted(expected.keys() | counts.keys()):
        readings = counts[key]
        if readings:
            values = readings[max(readings)]
            if len(values) > 1:
                review.append(list(key))
                continue
            actual = next(iter(values))
        elif data['empty'] == 'keep':
            continue
        else:
            actual = 0
        delta = actual - expected[key]
        if signed and readings and area == 'DRY' and abs(delta) <= 25:
            continue
        if delta:
            pair = ['LOST', area] if delta > 0 else [area, 'LOST']
            moves.append([*key, *pair, abs(delta)])
    return dict(label=sum(m[-1] for m in moves), moves=moves, review=review)


def decode(page):
    area, cutoff, erase = page['heading']
    return dict(area=area, cutoff=cutoff, empty='zero' if erase else 'keep',
                opening=[[p,l,q,'ml'] for p,l,q,_ in page['lines']],
                scans=[[p,l,1,'paper',n,'ml'] for p,l,_,n in page['lines'] if n is not None])
'''
alternate = '''
from itertools import groupby


def evaluate(p, signed):
    room = p['area']
    ledger = [((s,lot),int(quantity(n,u,'ml'))) for s,lot,n,u in p['opening']]
    records = {r[0]:r for r in p.get('moves',[])}
    for _, status, plan, actual, src, dst, item, lot, n, unit in records.values():
        if status == 'done' and actual is not None and actual <= p['cutoff']:
            for location, direction in [(src,-1),(dst,1)]:
                if location == room:
                    ledger.append(((item,lot), direction*int(quantity(n,unit,'ml'))))
    by_key = lambda r: r[0]
    total = {key:sum(x[1] for x in group)
             for key,group in groupby(sorted(ledger),by_key)}
    scans = {}
    for sku, code, attempt, operator, n, u in sorted(p['scans'],key=lambda s:s[2]):
        earlier, readings = scans.get((sku,code),(None,[]))
        scans[sku,code] = attempt, (readings if earlier == attempt else []) + [
            int(quantity(n,u,'ml'))]
    card = dict(label=0,moves=[],review=[])
    for k in sorted(set(scans).union(total)):
        values = scans[k][1] if k in scans else []
        if not values and p['empty']=='keep':
            continue
        if values and min(values)!=max(values):
            card['review'].append(list(k))
            continue
        missing = total.get(k,0) - (values[0] if values else 0)
        minimum = 26 if values and room=='DRY' and signed else 1
        if abs(missing) >= minimum:
            locations = [room,'LOST'][::1 if missing > 0 else -1]
            card['moves'].append([*k,*locations,abs(missing)])
            card['label'] += abs(missing)
    return card


def decode(page):
    room,t,zero = page['heading']
    record = dict(area=room,cutoff=t,empty=['keep','zero'][zero],opening=[],scans=[])
    for item,code,onhand,n in page['lines']:
        record['opening'].append([item,code,onhand,'ml'])
        if n is not None:
            record['scans'].append([item,code,1,'paper',n,'ml'])
    return record
'''
fault = ('readings[max(readings)]','readings[min(readings)]')
samples = '''
BASE = dict(area='DRY',cutoff=20,empty='zero', opening=[
    ['S','Z',1,'l'],['S','Q',20,'ml'],['F','T',2,'l']],
    scans=[['S','Z',1,'nick',975,'ml'],['F','T',1,'nick',2100,'ml']])
TWIN = dict(BASE,area='COLD')
FIRST = dict(label=145, moves=[['F','T','LOST','DRY',100],['S','Q','DRY','LOST',20],
                              ['S','Z','DRY','LOST',25]],review=[])
PEER = dict(label=145, moves=[['F','T','LOST','COLD',100],['S','Q','COLD','LOST',20],
                             ['S','Z','COLD','LOST',25]],review=[])
REVISED = dict(label=120, moves=FIRST['moves'][:2],review=[])
M = [3,'done',30,20,'EXT','DRY','F','T',1,'l']
SECOND = dict(BASE,moves=[M,M,[4,'done',16,21,'DRY','EXT','S','Q',20,'ml']])
LATER = dict(label=945,moves=[['F','T','DRY','LOST',900],*FIRST['moves'][1:]],review=[])
ARCHIVE = dict(heading=['DRY',20,True],lines=[['S','Z',1000,975],['S','Q',20,None],['F','T',2000,2100]])
'''
checks = [
    (1,'attempts','spec','A newer full recount removes disputes and attempts compare normalized volumes.', '''
p = dict(BASE,empty='keep',scans=[
 ['F','T',3,'S',1,'l'],['F','T',2,'A',2,'l'],['F','T',3,'B',1000,'ml'],
 ['S','Q',1,'S',25,'ml'],['S','Q',1,'A',24,'ml'],['S','Q',1,'C',24,'ml']])
self.assertEqual(self.put(p),dict(label=1000,moves=[['F','T','DRY','LOST',1000]],review=[['S','Q']]))
'''),
    (1,'unlisted','spec','Sum repeated opening lines and retain zero counts and newly found lots.', '''
p = dict(BASE,empty='keep',opening=BASE['opening']*2,scans=[
 ['S','Q',1,'S',0,'ml'], ['B','Q',1,'J',2,'ml']])
self.assertEqual(self.put(p),dict(label=42,moves=[
 ['B','Q','LOST','DRY',2],['S','Q','DRY','LOST',40]],review=[]))
'''),
    (2,'backdate','incident','Use the effective date and final state and include newly arrived stock.', '''
p = dict(BASE,scans=[],opening=[],moves=[
 [1,'draft',20,19,'A','DRY','Q','A',1,'l'], [2,'done',9,None,'A','DRY','Q','A',1,'l'],
 [3,'done',28,20,'A','DRY','Q','A',1,'l'],[4,'done',1,6,'DRY','DRY','Q','A',1,'l'],
 [5,'done',1,3,'DRY','X','Q','A',250,'ml']])
self.assertEqual(self.put(p),dict(label=750,moves=[['Q','A','DRY','LOST',750]],review=[]))
'''),
    (4,'bounds','approval','A small difference on a disputed line never bypasses human review.', '''
self.signed()
p=dict(BASE,scans=[['F','T',1,'S',1974,'ml'],['S','Q',1,'A',18,'ml'],['S','Q',1,'J',19,'ml'],
                    ['S','Z',1,'J',1025,'ml']])
self.assertEqual(self.put(p),dict(label=26,moves=[['F','T','DRY','LOST',26]],review=[['S','Q']]))
'''),
]

