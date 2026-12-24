"""Installment collections on a graduated tuition schedule."""
title = 'Tuition invoices and reversed collections'
briefs = [
    "Get the registrar’s installment invoices through the relay. Keep the counter receipts working.",
    "The June bank file includes reversed collections. Reconcile the outstanding dates for us.",
    "Bring the detached campus terminals back online without charging twice.",
    "The bursar signed the revised application order. Correct closed cards as well.",
]
draft = """
The bursar wants all campus collections applied back to front. No approval yet.
The current desk rule stays in force for every plan until signature.
"""
opening = """
For an opening send op=schedule, plan, cents (positive integer) and terms.
Each term is [ISO due date, Tryton term type, value]. Use fixed cents,
percent as a fraction of the remaining principal, percent_on_total as
a fraction of the whole, and final remainder with value 0. Ratio strings
use decimal fractions. Amounts are nonnegative. Only one remainder, last.
Reject an invalid term type, nonpositive principal or missing final remainder.

Use the PaymentTerm schedule in feed order and round each value to a cent
using the ERP currency rule. An earlier term can consume the entire balance.
Sum equal maturity dates. Statement buckets are ISO dates of open amounts.
A genuine duplicate maturity represents an additional term.
"""
incident = """
A payment on a two-date plan covered the first date and part of the next.
The terminal reset the entire schedule on reversal and lost a later receipt.

Accept op=collect with a unique bank key in key and positive cents. For
op=reverse, key identifies one still-active receipt to cancel in full.
Never reuse a key. Reject overpayment, zero collections, absent or repeated
reversals. Reapply the sum of active collections to the earliest maturity
first, exhausting each date before moving on, irrespective of feed order.
Keep only unpaid balances and a collected bucket for the active total.
"""
format = """
Packed tuition slips use plan|principal|date:code:value|... in feed order.
Principal and F are whole cents. R is the remainder and carries 0.
P and T mean percent and percent_on_total. Their legacy decimal percentage
points become a fractional string with trailing fractional zeroes removed
(50 becomes "0.5", 100 becomes "1"). Emit exactly the schedule fields.
"""
signed = """
Approved with a narrower scope. Only plan campus with at least three distinct
nonzero maturity dates in the original schedule applies active collections
latest first. These accounts retain the same eligibility after dates clear.
Every other schedule stays earliest first, including short campus schedules.
"""
source = '''
"""Offline projection of Tryton account.invoice.payment_term."""
from decimal import Decimal
from types import SimpleNamespace
from trytond.modules.account_invoice.payment_term import PaymentTerm
from .erp import money


class Slip:
    def __init__(self, row):
        self.due, self.kind, self.value = row

    def get_date(self, date):
        return self.due

    def get_value(self, remainder, amount, currency):
        if self.kind == 'remainder':
            return remainder
        if self.kind == 'fixed':
            return Decimal(self.value)
        base = amount if self.kind == 'percent_on_total' else remainder
        return money(base * Decimal(self.value), 1)


def maturities(cents, rows):
    sheet = SimpleNamespace(lines=[Slip(row) for row in rows])
    currency = SimpleNamespace(is_zero=lambda amount: not amount)
    return [(due, int(value)) for due, value in
            PaymentTerm.compute(sheet, Decimal(cents), currency, None)]
'''
probe = "source.maturities(75, [['2026-09-01','fixed',12],['2026-10-01','remainder',0]])"
expected = [('2026-09-01',12), ('2026-10-01',63)]
policy = '''
from collections import Counter
from decimal import Decimal
from .source import maturities

SIGNED = __SIGNED__
ADJUST = __ADJUST__


def decode(packed):
    plan, principal, *data = packed.split('|')
    terms = []
    for item in data:
        due, code, amount = item.split(':')
        kind = {'P':'percent', 'T':'percent_on_total', 'F':'fixed', 'R':'remainder'}[code]
        value = format((Decimal(amount) / 100).normalize(), 'f') if code in 'PT' else int(amount)
        terms.append([due, kind, value])
    return dict(op='schedule', plan=plan, cents=int(principal), terms=terms)


def calculate(stream):
    head, *tail = stream
    if head['op'] != 'schedule' or head['cents'] <= 0:
        raise ValueError
    kinds = [x[1] for x in head['terms']]
    if kinds[-1:] != ['remainder'] or set(kinds[:-1]) - {'fixed','percent','percent_on_total'}:
        raise ValueError
    dates = Counter()
    for due, value in maturities(head['cents'], head['terms']):
        dates[due] += value
    late = SIGNED and head['plan'] == 'campus' and len(dates) >= 3
    keys = {}
    for entry in tail:
        key = entry.get('key')
        if ADJUST and entry['op'] == 'collect' and key not in keys and entry['cents'] > 0:
            keys[key] = entry['cents']
        elif ADJUST and entry['op'] == 'reverse' and keys.get(key):
            keys[key] = 0
        else:
            raise ValueError
        if sum(keys.values()) > head['cents']:
            raise ValueError
    paid = sum(keys.values())
    remaining = paid
    for due in sorted(dates, reverse=late):
        part = min(remaining, dates[due])
        dates[due] -= part
        remaining -= part
    dates['collected'] = paid
    return dates
'''
alternate = [('''    remaining = paid
    for due in sorted(dates, reverse=late):
        part = min(remaining, dates[due])
        dates[due] -= part
        remaining -= part''', '''    uncollected = head['cents'] - paid
    for due in sorted(dates, reverse=not late):
        dates[due] = min(uncollected, dates[due])
        uncollected -= dates[due]''')]
book = dict(op='schedule', plan='campus', cents=1001, terms=[
    ['2026-10-01','percent','0.5'], ['2026-09-01','percent','0.5'],
    ['2026-11-01','remainder',0]])
packed = 'campus|1001|2026-10-01:P:50|2026-09-01:P:50|2026-11-01:R:0'
original = final_open = {'2026-09-01':250, '2026-10-01':500, '2026-11-01':251}
action = dict(op='collect', key='T2', cents=302)
after = {'2026-10-01':448, '2026-11-01':251, 'collected':302}
final = {'2026-09-01':250, '2026-10-01':449, 'collected':302}
corruption = ('reverse=late', 'reverse=True', 'test_2_delivery')
tests = [
    (1, 'schedule_mix', 'opening', 'Combine fixed and total percentages at a shared date without rounding twice.', """
        self.post(body=dict(OTHER, terms=[['2026-09-01','fixed',100], ['2026-09-01','percent_on_total','0.5'],
                                         ['2026-10-01','remainder',0]]))
        self.assertEqual(self.read(), {'2026-09-01':600, '2026-10-01':401})
        with self.assertRaises(ValueError):
            self.post('bad', dict(OTHER, terms=OTHER['terms'][:-1]), 'b')
    """),
    (2, 'unwind', 'incident', 'Reverse one payment, then reject duplicate keys, double reversals and excess.', """
        self.post()
        self.post('x', ACTION)
        self.post('y', dict(ACTION, key='T3', cents=150))
        self.post('z', dict(op='reverse', key='T2'))
        self.assertEqual(self.read(), {'2026-09-01':100,'2026-10-01':500,'2026-11-01':251,'collected':150})
        for i, bad in enumerate([ACTION, dict(op='reverse', key='T2'), dict(ACTION, key='T4', cents=852)]):
            with self.assertRaises(ValueError):
                self.post('bad'+str(i), bad)
        self.assertEqual(len(self.events()), 4)
    """),
    (4, 'short_plan', 'signed', 'Retain oldest-first allocation for three terms on two dates.', """
        terms = [BOOK['terms'][0], ['2026-10-01','fixed',2], BOOK['terms'][-1]]
        self.post(body=dict(BOOK, terms=terms))
        self.post('x', ACTION)
        self.assertEqual(self.read(), {'2026-10-01':200,'2026-11-01':499,'collected':302})
    """),
]
