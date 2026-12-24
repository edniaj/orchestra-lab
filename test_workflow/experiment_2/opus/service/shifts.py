title = "Recover conflicting overnight service shifts"
briefs = [
    "Give the branch desk a reliable overnight roster. Our two terminals disagree after a booking arrives late.",
    "Audit needs to correct bad clock entries together and still see the roster operators saw earlier.",
    "Bring in the old duty cards. A transfer can fail halfway through a page.",
    "The regional agreement is signed. Apply it to previous bookings as well, keeping payroll compatible.",
]

adapter = '''
from datetime import timedelta
from types import SimpleNamespace
from trytond.modules.project_plan.work import Work


def hours(minutes):
    return Work.hours.fget(SimpleNamespace(duration=timedelta(minutes=minutes)))
'''
public = "self.assertEqual(product.hours(90), 1.5)"
operations = '''
The overnight desk gets one branch journal per worker per duty date. A booking
has shift (string), start and end (distinct local minutes from 0 through 1439)
and kind ("desk" or "reserve"). When end precedes start, add one day to end.
An event {"cancel": shift} removes the booking if present. Follow terminal
business order. Last action wins for each shift.

Allocate the surviving bookings newest first, regardless of kind. An overlap
with any accepted interval puts the whole candidate on hold. Touching end
points are fine. Recompute on cancellations. Return the exact fields value
(accepted minutes), hours (Tryton planning hours), roster (accepted shift IDs
in start order) and held (held IDs in ascending lexical order).
'''
draft = "Give every regular desk booking precedence over reserve shifts everywhere."
legacy = "A duty card {job, clock, span} is a desk shift. Its ID is job, start is clock and span is minutes. Wrap the end minute modulo 1440."
signed = "Reserve staff cannot displace desk shifts. Allocate desk shifts first, then reserve shifts, newest first within each kind."
decode = '''
def decode(row):
    return dict(shift=row["job"],start=row["clock"],end=(row["clock"]+row["span"])%1440,kind="desk")
'''
reference = '''
def render(events, revised):
    shifts = {}
    for n, row in enumerate(events):
        if "cancel" in row:
            shifts.pop(row["cancel"], None)
            continue
        start, end = row["start"], row["end"]
        if end < start:
            end += 1440
        shifts[row["shift"]] = (revised and row["kind"]=="desk", n, start, end)
    booked, waiting = [], []
    for code in sorted(shifts,key=shifts.get,reverse=True):
        _,_,start,end = shifts[code]
        if any(a < end and start < b for a,b,_ in booked):
            waiting.append(code)
        else:
            booked.append((start,end,code))
    minutes = sum(b-a for a,b,_ in booked)
    return dict(value=minutes,hours=hours(minutes),roster=[k for a,b,k in sorted(booked)],held=sorted(waiting))
'''
alternate = '''
def render(events, revised):
    newest = {}
    for event in reversed(events):
        code = event.get("cancel",event.get("shift"))
        newest.setdefault(code,event)
    records = [r for r in newest.values() if "shift" in r]
    if revised:
        records.sort(key=lambda r:r["kind"]!="desk")
    occupied = 0
    shifts, held = [], []
    for row in records:
        first = row["start"]
        duration = (row["end"]-first)%1440
        mask = ((1 << duration)-1) << first
        if occupied & mask:
            held.append(row["shift"])
        else:
            occupied |= mask
            shifts.append((first,row["shift"]))
    total = occupied.bit_count()
    return dict(roster=[s for _,s in sorted(shifts)],held=sorted(held),hours=hours(total),value=total)
'''
fault = ("a < end and start < b", "a <= end and start <= b")
BASE = dict(shift="A",start=1320,end=60,kind="desk")
OLD = dict(job="A",clock=1320,span=180)
CARD = dict(value=180,hours=3.,roster=["A"],held=[])
STREAM = [BASE,dict(shift="B",start=1200,end=1350,kind="reserve"),
          dict(shift="C",start=1140,end=1200,kind="desk")]
INITIAL = dict(value=210,hours=3.5,roster=["C","B"],held=["A"])
REVISED = dict(value=240,hours=4.,roster=["C","A"],held=["B"])
checks = [
    (1,"release","operations","Cancellation restores a held midnight shift even without another booking.",'''
self.series()
self.send("close",7,{"cancel":"B"})
self.assertEqual(self.view(),dict(value=240,hours=4.,roster=["C","A"],held=[]))
'''),
    (2,"move","incident","Moving a booking to an earlier business position changes priority without changing old views.",'''
self.series()
self.edit({"1":[1,BASE],"0":[1,STREAM[1]]},3)
self.assertEqual(self.view(),REVISED)
self.assertEqual(self.view(through=3),INITIAL)
'''),
    (4,"compete","approval","Within the same kind the newest shift still wins.",'''
events = [BASE,dict(STREAM[1],kind="desk")]
self.assertEqual(self.series(events,"R-2"),dict(value=150,hours=2.5,roster=["B"],held=["A"]))
'''),
]
