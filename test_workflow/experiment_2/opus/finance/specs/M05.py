"""Frozen-date levies, tax groups and partial credit notes."""
title = 'Catering levy and credit notes'
briefs = [
    "Start sending catering invoices through the tax relay. The city levy is throwing off our totals.",
    "Resolve the disputed credit notes from the canteen desk, including partial returns.",
    "Import the old tax tapes and let the desk resume crediting those bills.",
    "Implement the kitchen exemption the board signed and correct the affected history.",
]
draft = """
Kitchen representatives requested a full tax holiday from June. Nobody has
signed. Apply ordinary catering terms to every plan until ratification.
"""
opening = """
op=invoice carries plan, date (ISO invoice date) and items. Each item is
[line identifier, positive integer portions, positive integer cents per
portion before taxes, class]. Classes are prepared and basic. Reject empty
bills, duplicate line identifiers, unknown classes and nonpositive figures.

Apply the Tryton tax sequence at the invoice date. Sequence 10 on prepared
items only is a 5-cent fixed levy per portion from 2026-05-01 to 2026-08-31,
both inclusive. It updates the unit price for sequence 20, a 10 percent VAT
on both classes year-round. Multiply per-unit taxes by line quantity, then
round each tax separately per line to cents with ERP currency rounding.
Display totals for net (before any taxes), levy and vat. Keep the card unchanged.
"""
incident = """
Receipt C-81 had three portions. Separate one-portion credits left more VAT
than the retained portion justified. From now on op=credit has note (unique
identifier) and rows, a nonempty list of [line identifier, positive portion
count]. Aggregate repeats within a note. Reject unknown or overdrawn lines,
invalid quantities and reused notes. op=rescind with note voids one active
note and frees its portions. Reject an absent or rescinded note.
Recompute taxes on the remaining quantities at the invoice date, never on the
delta alone. Add a credited bucket for the gross difference between original
and retained goods including both taxes, under the same tariff.
"""
format = """
The packed ribbon is a JSON array [DD/MM/YYYY, plan, rows]. Each row is
[identifier, class code, portions, unit price]. P means prepared and B means
basic. Unit price is a two-decimal major currency string. Restore the feed
invoice object, converting prices to integer cents without binary rounding.
"""
signed = """
Adopt the fixed levy waiver only for plan kitchen invoices dated 2026-06-01
through 2026-06-30 inclusive. Keep VAT on the actual revised taxable base.
Recompute both sides of all credit differences. No other tax or date changes.
"""
source = '''
"""Local rate rows fed into account.tax without live database lookups."""
from decimal import Decimal
from datetime import date
from trytond.modules.account.tax import Tax
from .erp import money


class Rate:
    _process_tax = Tax._process_tax
    childs = ()

    def __init__(self, fixed):
        self.sequence = self.id = 10 if fixed else 20
        self.type = 'fixed' if fixed else 'percentage'
        self.amount, self.rate = Decimal(5), Decimal('0.10')
        self.update_unit_price = fixed
        self.start_date = date(2026, 5, 1) if fixed else None
        self.end_date = date(2026, 8, 31) if fixed else None


def taxes(day, price, portions, prepared):
    rates = [Rate(False)]
    if prepared:
        rates.append(Rate(True))
    values = Tax.compute(rates, Decimal(price), portions, date.fromisoformat(day))
    return {row['tax'].sequence: int(money(row['amount'], 1)) for row in values}
'''
probe = "source.taxes('2026-07-01', 80, 3, True)"
expected = {10:15, 20:26}
policy = '''
from collections import Counter
from datetime import datetime
from decimal import Decimal
import json
from .source import taxes

SIGNED = __SIGNED__
ADJUST = __ADJUST__


def decode(packed):
    day, plan, lines = json.loads(packed)
    items = [[key, count, int(Decimal(price)*100), {'P':'prepared','B':'basic'}[kind]]
             for key, kind, count, price in lines]
    return dict(op='invoice', plan=plan, date=datetime.strptime(day,'%d/%m/%Y').date().isoformat(),
                items=items)


def calculate(stream):
    head, *tail = stream
    if head['op'] != 'invoice' or not head['items']:
        raise ValueError
    day = head['date']
    waived = SIGNED and head['plan'] == 'kitchen' and '2026-06-01' <= day <= '2026-06-30'
    quantities = {}
    for line, qty, price, kind in head['items']:
        if line in quantities or min(qty, price) <= 0 or kind not in ('prepared', 'basic'):
            raise ValueError
        quantities[line] = qty

    def totals(remaining):
        result = Counter()
        for code, _, price, kind in head['items']:
            count = remaining[code]
            parts = taxes(day, price, count, kind == 'prepared' and not waived)
            result['net'] += count * price
            result['levy'] += parts.get(10, 0)
            result['vat'] += parts[20]
        return result

    opened = totals(quantities)
    notes = {}
    for event in tail:
        key = event.get('note')
        if ADJUST and event['op'] == 'credit' and key not in notes and event['rows']:
            notes[key] = event['rows']
            for line, count in notes[key]:
                if count <= 0 or count > quantities.get(line, 0):
                    raise ValueError
                quantities[line] -= count
        elif ADJUST and event['op'] == 'rescind' and notes.get(key):
            for line, count in notes[key]:
                quantities[line] += count
            notes[key] = None
        else:
            raise ValueError
    balance = totals(quantities)
    balance['credited'] = sum(opened.values()) - sum(balance.values())
    return balance
'''
alternate = [('''    opened = totals(quantities)
    notes = {}''','''    opened = totals(quantities)
    notes, consumed = {}, Counter()'''),
('''            notes[key] = event['rows']
            for line, count in notes[key]:
                if count <= 0 or count > quantities.get(line, 0):
                    raise ValueError
                quantities[line] -= count''','''            claim = Counter()
            for line, count in event['rows']:
                if count <= 0:
                    raise ValueError
                claim[line] += count
            if not (consumed + claim <= Counter(quantities)):
                raise ValueError
            notes[key] = claim
            consumed.update(claim)'''),
('''            for line, count in notes[key]:
                quantities[line] += count''','''            consumed.subtract(notes[key])'''),
('    balance = totals(quantities)', '    balance = totals(Counter(quantities) - consumed)')]
book = dict(op='invoice', plan='kitchen', date='2026-06-01',
            items=[['H',4,115,'prepared'],['D',2,55,'basic']])
packed = '["01/06/2026","kitchen",[["H","P",4,"1.15"],["D","B",2,"0.55"]]]'
original = dict(net=570, levy=20, vat=59)
final_open = dict(net=570, vat=57)
action = dict(op='credit', note='C1', rows=[['H',1],['H',1]])
after = dict(net=340, levy=10, vat=35, credited=264)
final = dict(net=340, vat=34, credited=253)
corruption = ('parts[20]', 'parts[20] + parts.get(10, 0)', 'test_1_book')
tests = [
    (1, 'tax_dates', 'opening', 'Use inclusive levy bounds and line-level rounding outside the levy period.', """
        for i, day in enumerate(['2026-04-30','2026-05-01','2026-08-31','2026-09-01']):
            items = [['P',1,105,'prepared'], ['Q',1,105,'prepared']]
            self.post('s'+str(i), dict(OTHER, date=day, items=items), 'abcd'[i])
            expected = dict(net=210, levy=10, vat=22) if i in (1,2) else dict(net=210, vat=20)
            self.assertEqual(self.read('abcd'[i]), expected)
    """),
    (2, 'credit_arithmetic', 'incident', 'Reprice retained portions and undo credits by note.', """
        self.post(body=dict(OTHER, items=[['H',3,100,'prepared']]))
        self.post('x', ACTION)
        self.assertEqual(self.read(), dict(net=100, levy=5, vat=10, credited=232))
        self.post('y', dict(op='rescind', note='C1'))
        self.assertEqual(self.read(), dict(net=300, levy=15, vat=32))
        with self.assertRaises(ValueError):
            self.post('z', ACTION)
    """),
    (2, 'overdraw', 'incident', 'Aggregate repeated lines and reject overdrawn or missing goods atomically.', """
        self.post()
        for i, rows in enumerate([[['H',3],['H',2]], [['D',1],['X',1]], [['H',0]]]):
            with self.assertRaises(ValueError):
                self.post('bad'+str(i), dict(ACTION, rows=rows))
        self.assertEqual(self.read(), ORIGINAL)
        self.assertEqual(len(self.events()), 1)
    """),
    (4, 'waiver_expiry', 'signed', 'Last invoice day qualifies, adjacent periods stay taxable.', """
        for ref, day, expected in [('a','2026-05-31',ORIGINAL), ('b','2026-06-30',OPEN),
                                   ('c','2026-07-01',ORIGINAL)]:
            self.post(ref, dict(BOOK, date=day), ref)
            self.assertEqual(self.read(ref), expected)
    """),
]
