title = 'Downstream lot trace and customer retrieval'
briefs = [
    'The packing house needs a downstream trace. Some reworked lots and split shipments are missing.',
    'Restore the partner feed and credit the product we already collected.',
    'Recover the old exposure files before the next inspection.',
    'The quality board narrowed the recall. Reissue affected notices under the signed rule.',
]
preview = '''
from exchange.erp import quantity


def preview(payload):
    return {'label': sum(int(quantity(*row[-2:], 'g')) for row in payload['ships'])}
'''
public = '''
    def test_bill_of_lading(self):
        from exchange.floor import preview
        self.assertEqual(preview(dict(ships=[[3,'done',7,'F','buyer',2,'kg']])),{'label':2000})
'''
draft = '''
The lab suggested excluding every heat-treated lot from the recall.
That suggestion has no effect. Include every process until a plant signs.
'''
spec = '''
A trace snapshot identifies seed [lot,first_affected_minute], a cutoff minute,
and hazard. Lot ids are global for this snapshot. Steps are production links
[move,state,minute,ingredient_lot,output_lot,process]. Shipments are
[move,state,minute,lot,buyer,amount,unit]. IDs are unique within each list.
Mass converts to whole grams. Minute values share a single clock.

Follow the done, lot-bearing records selected by stock_lot.LotTrace.
A missing lot is null. As in production.stock.LotTrace, follow input to
output. One affected input affects every linked output at the step minute.
Use only events up to and including cutoff, on or after the input lot first
became affected. Continue through same-minute runs and rework loops. Keep the
earliest exposure per lot. Ignore previous shipments from a later affected
lot and count each eligible shipment once even on converging paths.

Return label (total grams still to recover), trace (pairs [lot,minute] sorted
by minute then lot) and notices (triples [buyer,lot,grams] aggregated and
sorted by buyer then lot). Suppress zero balances. A recovered shipment
never changes the exposure clock or production history.
'''
example = dict(seed=['Z',100],cutoff=300,hazard='residue',
               steps=[[1,'done',129,'Z','Y','mill']],ships=[[7,'done',140,'Y','BB',2,'kg']])
incident = '''
Recovery imports add an optional returns list. Rows are
[return_id,shipment_move,state,minute,amount,unit]. A return can be repeated
identically after a reconnect. Credit it once by return_id. Only done
returns at or after shipment and through cutoff count. Ignore unmatched
receipts. Limit the credit at the individual shipment amount before grouping
by customer and lot. Never offset a different shipment with an overage.
'''
format = '''
cause is [hazard,lot,first_minute,last_minute]. All retained work and sales
were completed. work rows are [minute,input,output,process]. Number them
from one in order. sales are [shipment,minute,buyer,lot,grams]. Returns
were not recorded in this export.
'''
approval = '''
For hazard culture only, stop propagation on edges marked validated.
Maintain the ordinary trace on all other edges, including unvalidated heat
treatment and alternate paths to the same output. No other hazard qualifies.
'''
reference = '''
from collections import defaultdict
from heapq import heappush, heappop
from types import SimpleNamespace as Row
from trytond.modules.stock_lot.stock import LotTrace


def done(state, lot):
    return LotTrace._is_trace_move(Row(state=state, lot=lot))


def evaluate(p, signed):
    limit = p['cutoff']
    edges = defaultdict(list)
    for _, state, minute, src, dst, process in p['steps']:
        if signed and p['hazard'] == 'culture' and process == 'validated':
            continue
        if src and done(state, dst):
            edges[src].append((minute, dst))
    seed, start = p['seed']
    queue = [(start, seed)]
    first = {}
    while queue:
        minute, lot = heappop(queue)
        if minute > limit or lot in first:
            continue
        first[lot] = minute
        for edge in edges[lot]:
            if edge[0] >= minute:
                heappush(queue,edge)
    receipts = defaultdict(list)
    for row in {r[0]:r for r in p.get('returns',[])}.values():
        _, shipment, status, minute, q, u = row
        if status == 'done' and minute <= limit:
            receipts[shipment].append((minute,int(quantity(q,u,'g'))))
    amounts = defaultdict(int)
    for move, status, minute, lot, buyer, q, u in p['ships']:
        if done(status,lot) and lot in first and first[lot] <= minute <= limit:
            credit = sum(n for t,n in receipts[move] if t >= minute)
            amounts[buyer,lot] += max(0,int(quantity(q,u,'g'))-credit)
    return dict(label=sum(amounts.values()),
                trace=[[l,t] for t,l in sorted((t,l) for l,t in first.items())],
                notices=[[b,l,n] for (b,l),n in sorted(amounts.items()) if n])


def decode(page):
    hazard, lot, start, cutoff = page['cause']
    return dict(seed=[lot,start],cutoff=cutoff,hazard=hazard,
                steps=[[i,'done',*row] for i,row in enumerate(page['work'],1)],
                ships=[[i,'done',t,l,b,n,'g'] for i,t,b,l,n in page['sales']])
'''
alternate = '''
from itertools import groupby
from collections import Counter


def evaluate(p, signed):
    seed, start = p['seed']
    end = p['cutoff']
    exposed = {seed:start} if start <= end else {}
    events = sorted(p['steps'],key=lambda x:x[2])
    for minute,group in groupby(events,key=lambda x:x[2]):
        if not start <= minute <= end:
            continue
        rows = [(i,o) for _,state,_,i,o,process in group if state=='done' and i and o
                and not (signed and process=='validated' and p['hazard']=='culture')]
        last = -1
        while len(exposed)!=last:
            last = len(exposed)
            for src,dst in rows:
                if src in exposed:
                    exposed.setdefault(dst,minute)
    lines = {}
    for key,status,t,lot,contact,q,unit in p['ships']:
        if status=='done' and exposed.get(lot,end+1) <= t <= end:
            lines[key] = [(contact,lot),t,int(quantity(q,unit,'g'))]
    seen = set()
    for ref,m,status,t,n,u in p.get('returns',[]):
        if ref not in seen and status=='done' and m in lines and lines[m][1]<=t<=end:
            lines[m][2] -= int(quantity(n,u,'g'))
            seen.add(ref)
    totals = Counter()
    for parties,_,grams in lines.values():
        if grams>0:
            totals[parties] += grams
    return {'label':sum(totals.values()),'notices':[[*k,totals[k]] for k in sorted(totals)],
            'trace':[[l,exposed[l]] for l in sorted(exposed,key=lambda k:(exposed[k],k))]}


def decode(page):
    hazard, product, first, last = page['cause']
    data = {'hazard':hazard,'seed':[product,first],'cutoff':last,'steps':[],'ships':[]}
    for link in page['work']:
        data['steps'].append([len(data['steps'])+1,'done']+link)
    for line in page['sales']:
        data['ships'].append([line[0],'done',line[1],line[3],line[2],line[4],'g'])
    return data
'''
fault = ('if edge[0] >= minute:', 'if edge[0] > minute:')
samples = '''
BASE = dict(hazard='culture',seed=['Z',2],cutoff=8,
            steps=[[1,'done',4,'B','C','heat'],[2,'done',4,'Z','B','validated'],
                   [3,'done',6,'C','Z','mill'],[4,'done',5,'Z','A','heat']],
            ships=[[11,'done',5,'C','South',1,'kg'],[12,'done',4,'B','North',300,'g'],
                   [13,'done',8,'A','North',20,'g'],[14,'done',2,'Z','West',50,'g']])
TWIN = dict(BASE,hazard='residue')
FIRST = PEER = dict(label=1370,trace=[['Z',2],['B',4],['C',4],['A',5]],notices=[
 ['North','A',20],['North','B',300],['South','C',1000],['West','Z',50]])
REVISED = dict(label=70,trace=[['Z',2],['A',5]],notices=[['North','A',20],['West','Z',50]])
SECOND = dict(BASE,returns=[[55,11,'done',7,200,'g'],[55,11,'done',7,200,'g'],
                            [56,11,'done',4,100,'g'],[57,12,'done',8,1,'kg']])
LATER = dict(label=870,trace=FIRST['trace'],notices=[['North','A',20],['South','C',800],['West','Z',50]])
ARCHIVE = dict(cause=['culture','Z',2,8],work=[[4,'B','C','heat'],[4,'Z','B','validated'],
                [6,'C','Z','mill'],[5,'Z','A','heat']],sales=[
 [11,5,'South','C',1000],[12,4,'North','B',300],[13,8,'North','A',20],[14,2,'West','Z',50]])
'''
checks = [
    (1,'clock','spec','Unfinished, unlabelled, premature and future events cannot contaminate a lot.', '''
p=dict(BASE, steps=BASE['steps']+[[8,'done',3,'C','Q','mill'],[9,'done',9,'A','P','mill'],
    [10,'draft',4,'Z','H','pack'],[11,'done',4,'Z',None,'mill']],
    ships=BASE['ships']+[[15,'done',3,'B','West',1,'kg'],[16,'draft',5,'C','West',2,'kg']])
self.assertEqual(self.put(p),FIRST)
'''),
    (1,'paths','spec','Earlier duplicate paths win and converging paths do not double count shipments.', '''
p=dict(BASE,steps=BASE['steps']+[[9,'done',3,'Z','A','heat'],[10,'done',4,'A','C','pack']])
self.assertEqual(self.put(p),dict(FIRST,trace=[['Z',2],['A',3],['B',4],['C',4]]))
'''),
    (2,'overage','incident','Excess returns stay on the originating shipment and later returns do not count.', '''
p=dict(SECOND,ships=BASE['ships']+[[18,'done',5,'B','North',100,'g']],
       returns=SECOND['returns']+[[59,18,'done',9,1,'kg'],[60,18,'draft',8,1,'kg']])
self.assertEqual(self.put(p),dict(label=970,trace=FIRST['trace'],notices=[
 ['North','A',20],['North','B',100],['South','C',800],['West','Z',50]]))
'''),
    (4,'bypass','approval','A validated path cannot block an independent later source on the same lot.', '''
self.signed()
p=dict(BASE,steps=BASE['steps']+[[7,'done',5,'A','B','mill']])
self.assertEqual(self.put(p),dict(REVISED,trace=[['Z',2],['A',5],['B',5]]))
'''),
]

