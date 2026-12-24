title = 'Forecast dispatch under dock closures'
briefs = [
    'Restore the forecast load sheets. The dock cannot take the loads currently printed for closed days.',
    'Reconcile shipped quantities before we replay the delayed forecast feed.',
    'Move our seasonal forecasts off the branch spreadsheet.',
    'Apply the express catch-up agreement, including the loads still on file.',
]
preview = '''
from exchange.erp import quantity


def preview(payload):
    return {'label': int(quantity(*payload['target'], 'g'))}
'''
public = '''
    def test_weight(self):
        from exchange.floor import preview
        self.assertEqual(preview({'target':[1,'t']}), {'label':1000000})
'''
draft = '''
The carrier offered unlimited weekend rollovers. No countersignature yet.
The current window is strict and every deferred packet needs a slot in it.
'''
spec = '''
The customer supplies start, end and today as integer days on a continuous
calendar. target and packet are [amount,unit] resolving to whole positive
grams. Each forecast is for a single lane, either express or standard.
Slots is a list [day,capacity_in_packets] with one row per available day.
An unlisted day is closed.

Follow stock_forecast.ForecastLine.get_moves and its distribute method.
Take whole packets from unmet demand. Spread them over all calendar days
from max(start,today) through end inclusive, using the pinned distribute
algorithm before considering dock availability. An expired window gets
no moves. Periods with no whole packets also get none.

On each day load the due packets plus backlog, limited by the day's capacity.
Unused slots expire. Do not pull tomorrow's packets forward. Roll excess to
the next day, stopping at end. The exact card is {label: grams scheduled,
loads: [[day,grams],...], pending: unmet grams still unscheduled}. Combine
loads by day in ascending order and omit zeroes. Pending includes any
remainder smaller than a packet. Use the same plan after a branch restart.
'''
example = dict(start=3,end=5,today=2,target=[2,'kg'],packet=[200,'g'],lane='standard',
               slots=[[3,5],[5,3]])
incident = '''
Scheduled and late dispatches now accompany each replacement as optional
moves rows [move,revision,state,planned_day,effective_day_or_null,forecast_link,
amount,unit]. Use the greatest revision per move once (same revisions agree).
As in stock_forecast.ForecastLine.get_quantity_executed, count all except
cancelled and generated forecast moves (forecast_link true). An effective
day wins over a planned day. Count from the original start through end,
including earlier days preceding today. Subtract executed grams before
splitting into packets. Excess execution leaves zero unmet demand. All
moves in a snapshot are already for this route and product.
'''
format = '''
window holds [start,end,as_of]. gross and pack are grams. rush is a boolean
for express service. spaces is a list of capacities starting at start,
including zeros for closed days. It may extend beyond end. Use no execution
credit because gross has already been netted.
'''
approval = '''
For express only, an active window may discharge overdue whole packets
on end + 1 using the advertised slots for that day. Keep the original
distribution window and execution cutoff. Do not reopen expired windows,
serve a fractional packet or use subsequent days.
'''
reference = '''
from trytond.modules.stock_forecast.forecast import ForecastLine


def evaluate(p, signed):
    weight = int(quantity(*p['target'],'g'))
    packet = int(quantity(*p['packet'],'g'))
    moves = {}
    for row in p.get('moves', ()):
        if row[0] not in moves or row[1] > moves[row[0]][1]:
            moves[row[0]] = row
    for _, _, state, planned, actual, generated, q, u in moves.values():
        day = planned if actual is None else actual
        if state != 'cancelled' and not generated and p['start'] <= day <= p['end']:
            weight -= int(quantity(q,u,'g'))
    weight = max(0,weight)
    start = max(p['today'],p['start'])
    days = p['end'] - start + 1
    slots = dict(p['slots'])
    loads = []
    if days > 0:
        due = ForecastLine.distribute(None, days, weight // packet)
        backlog = 0
        for i in range(days + int(signed and p['lane']=='express')):
            backlog += due.get(i,0)
            take = min(backlog, slots.get(start+i,0))
            if take:
                loads.append([start+i,take*packet])
                backlog -= take
    scheduled = sum(n for _,n in loads)
    return dict(label=scheduled,loads=loads,pending=weight-scheduled)


def decode(page):
    start, end, today = page['window']
    return dict(start=start,end=end,today=today, target=[page['gross'],'g'],
                packet=[page['pack'],'g'], lane='express' if page['rush'] else 'standard',
                slots=[list(x) for x in enumerate(page['spaces'],start)])
'''
alternate = '''
from itertools import groupby


def buckets(days, count):
    base, extra = divmod(count,days)
    dense = extra * 2 > days
    n = days-extra if dense else extra
    result = [base+int(dense)] * days
    for i in range(n):
        index = i * days // n + (days // n // 2)
        if dense:
            result[-1-index] -= 1
        else:
            result[index] += 1
    return result


def evaluate(p, signed):
    seq = sorted(p.get('moves',()),key=lambda m:m[0])
    net = int(quantity(*p['target'],'g'))
    for _,rows in groupby(seq,lambda m:m[0]):
        row = max(rows,key=lambda r:r[1])
        when = row[4] if row[4] is not None else row[3]
        if not row[5] and row[2]!='cancelled' and p['start'] <= when <= p['end']:
            net -= int(quantity(*row[6:],'g'))
    net = max(net,0)
    pack = int(quantity(*p['packet'],'g'))
    begin = max(p['start'],p['today'])
    span = 1+p['end']-begin
    plan = []
    sent = 0
    if span > 0:
        target = buckets(span,net//pack)
        final = p['end'] + (p['lane']=='express' and signed)
        for day,limit in sorted(p['slots']):
            if begin <= day <= final:
                due = sum(target[:day-begin+1])
                qty = min(limit,due-sent)
                if qty:
                    sent += qty
                    plan.append([day,qty*pack])
    return {'label':sent*pack,'loads':plan,'pending':net-sent*pack}


def decode(page):
    result = dict(zip(('start','end','today'),page['window']))
    result.update(target=[page['gross'],'g'], packet=[page['pack'],'g'],
                  lane=['standard','express'][page['rush']], slots=[])
    for limit in page['spaces']:
        result['slots'].append([result['start']+len(result['slots']),limit])
    return result
'''
fault = ("planned if actual is None else actual", "planned")
samples = '''
BASE = dict(start=8,end=12,today=10,target=['1.45','kg'],packet=[200,'g'],
            lane='express',slots=[[13,2],[10,9],[12,2],[14,9]])
TWIN = dict(BASE,lane='standard')
FIRST = PEER = dict(label=800,loads=[[10,400],[12,400]],pending=650)
REVISED = dict(label=1200,loads=[[10,400],[12,400],[13,400]],pending=250)
SECOND = dict(BASE,moves=[
 [1,3,'done',13,8,False,1,'kg'],[1,2,'done',9,8,False,400,'g'],
 [2,1,'draft',9,None,True,1,'kg'],[3,1,'cancelled',10,None,False,50,'g']])
LATER = dict(label=400,loads=[[10,200],[12,200]],pending=50)
ARCHIVE = dict(window=[8,12,10],gross=1450,pack=200,rush=True,spaces=[0,0,9,0,2,2,9])
'''
checks = [
    (1,'sparse','spec','Sparse forecasts retain Tryton spacing before closed-day deferrals.', '''
p=dict(BASE,start=1,today=1,end=7,slots=[[i,4] for i in (1,3,5,6,7)],target=[450,'g'])
self.assertEqual(self.put(p),dict(label=400,loads=[[3,200],[5,200]],pending=50))
'''),
    (1,'dense','spec','Do not pull dense forecast demand into an earlier free slot.', '''
p=dict(BASE,start=1,today=1,end=5,slots=[[i,9] for i in range(1,6)],target=[800,'g'])
self.assertEqual(self.put(p),dict(label=800,loads=[[1,200],[2,200],[4,200],[5,200]],pending=0))
'''),
    (2,'executed','incident','Fallback dates and assigned movements can exhaust a forecast before the current day.', '''
r=[5,1,'assigned',8,None,False,2,'kg']
p=dict(BASE,moves=[r,r])
self.assertEqual(self.put(p),dict(label=0,loads=[],pending=0))
r[6:]=[200,'g']
self.assertEqual(self.put(p,version=2),dict(label=800,loads=[[10,400],[12,400]],pending=450))
'''),
    (4,'expired','approval','A signed lane never reopens a past forecast or assigns fractional packets.', '''
self.signed()
self.assertEqual(self.put(dict(BASE,today=13)),dict(label=0,loads=[],pending=1450))
self.assertEqual(self.put(dict(BASE,target=[199,'g']),version=2),dict(label=0,loads=[],pending=199))
'''),
    (4,'credit','approval','The recovery slot stays outside the execution credit window.', '''
self.signed()
r=[5,1,'done',8,13,False,2,'kg']
self.assertEqual(self.put(dict(BASE,moves=[r])),REVISED)
'''),
]

