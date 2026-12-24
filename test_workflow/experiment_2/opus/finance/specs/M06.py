"""Whole-line payment scheduling against a constrained cash envelope."""
title = 'Supplier payment runs with blocked and failed transfers'
briefs = [
    "Schedule whole supplier lines against the cash envelope. Payables needs a reproducible selection.",
    "The clearing house sent failures after cutoff. Rebuild the proposed run as holds and failures arrive.",
    "Bring the old payment batches into the same queue without losing the original approvals.",
    "Apply the signed priority arrangement to the affected suppliers and refresh past selections.",
]
draft = """
Aid suppliers have asked for all invoices to be selected oldest first even
when cash would be left idle. Until approved, keep the ordinary batching
rule for everyone, including overdue aid suppliers.
"""
opening = """
Use op=run with plan, cutoff (ISO), cap (positive cents) and lines. A line
is [id, maturity ISO, account type, blocked flag, company amount, second
currency amount or null, payments]. IDs are unique strings. Monetary figures
are signed integer cents on invoice lines. Each prior payment is
[bank id, state, positive cents]. Bank ids are unique within the run.

Use Tryton account_payment move-line payment amounts. Only payables are
candidates. Take the absolute second amount when present including zero,
otherwise absolute company amount. Subtract all payments except failed ones.
Skip zero or negative residuals, blocked lines and maturities after cutoff.
Reject nonpositive cap and duplicate line or payment identifiers.

Reserve whole remaining lines, never exceeding cap. Maximize cents scheduled,
then number of lines, then choose the lexicographically earliest sorted list
of (maturity,id). Keep each selected amount in pay/id with the actual id
after the slash. Report residual capacity in unused. Runs contain up to 40
lines with cap up to 20,000 cents. All eligible lines share one settlement
currency. This screen only reserves funds.
"""
incident = """
The bank may report a failure after the first selection. op=failed with bank
changes a matching nonfailed prior payment to failed. op=hold and op=free
carry line and toggle the block. Reject missing identifiers, repeated failures
and attempts to set an existing block state. op=resize carries a new positive
cap. Recompute the entire proposed selection after each accepted change.
No funds have left the bank yet.
"""
format = """
The packed gateway object is JSON with fields group, asof, limit and bills.
group is plan. asof is ISO cutoff. limit is integer cap. Each bill is
[id, date, account, hold, primary, foreign, old]. Accounts P, R and X map
to payable, receivable and other. hold is 1 or 0 converted to boolean.
Foreign '-' means null. old contains payment triples with codes F, S or W
for failed, succeeded and processing. Preserve transmission order.
"""
signed = """
Approved only for plan aid where an eligible candidate has matured at least
30 calendar days before cutoff. Continue to maximize cents, then choose
the earliest sorted (maturity,id) list directly, dropping the line-count
preference. Re-evaluate eligibility after every change. No effect on a run
with only recent eligible lines, regardless of blocked overdue items.
"""
source = '''
"""Detached view of Tryton account_payment move-line residuals."""
from types import SimpleNamespace as Row
from trytond.modules.account_payment.account import MoveLine


def outstanding(lines):
    records = []
    for key, _, kind, _, primary, second, payments in lines:
        type_ = Row(payable=kind == 'payable', receivable=kind == 'receivable')
        records.append(Row(id=key, account=Row(type=type_), credit=primary, debit=0,
                           second_currency=second is not None, amount_second_currency=second,
                           payments=[Row(state=s, amount=v) for _, s, v in payments]))
    return MoveLine.get_payment_amount(records, 'payment_amount')
'''
probe = """source.outstanding([['n','2026-01-20','payable',False,-800,250,[['r','failed',5],['s','processing',30]]]])"""
expected = {'n':220}
policy = '''
import json
from copy import deepcopy
from datetime import date
from .source import outstanding

SIGNED = __SIGNED__
ADJUST = __ADJUST__


def decode(packed):
    raw = json.loads(packed)
    lines = []
    kinds = dict(P='payable', R='receivable', X='other')
    states = dict(F='failed', S='succeeded', W='processing')
    for key, due, kind, hold, primary, second, old in raw['bills']:
        payments = [[bank, states[state], amount] for bank, state, amount in old]
        lines.append([key, due, kinds[kind], bool(hold), primary,
                      None if second == '-' else second, payments])
    return dict(op='run', plan=raw['group'], cutoff=raw['asof'], cap=raw['limit'], lines=lines)


def select(candidates, cap, priority):
    def rank(ids):
        return (0 if priority else -len(ids), ids)
    choices = {0: ()}
    for index, (_, _, value) in enumerate(candidates):
        for used, ids in list(choices.items()):
            total = used + value
            new = ids + (index,)
            if total <= cap and (total not in choices or rank(new) < rank(choices[total])):
                choices[total] = new
    return choices[max(choices)]


def calculate(stream):
    head, *tail = stream
    if head['op'] != 'run' or head['cap'] <= 0:
        raise ValueError
    cap = head['cap']
    lines = deepcopy(head['lines'])
    index, banks = {}, {}
    for row in lines:
        if row[0] in index:
            raise ValueError
        index[row[0]] = row
        for payment in row[-1]:
            if payment[0] in banks:
                raise ValueError
            banks[payment[0]] = payment
    for change in tail:
        op = change['op']
        if not ADJUST:
            raise ValueError
        if op == 'resize' and change['cap'] > 0:
            cap = change['cap']
        elif op == 'failed' and change['bank'] in banks and banks[change['bank']][1] != 'failed':
            banks[change['bank']][1] = 'failed'
        elif op in ('hold', 'free') and change['line'] in index:
            line = index[change['line']]
            if line[3] == (op == 'hold'):
                raise ValueError
            line[3] = op == 'hold'
        else:
            raise ValueError
    due = outstanding(lines)
    options = sorted((day, key, due[key]) for key, day, kind, blocked, *_ in lines
                     if kind == 'payable' and not blocked and day <= head['cutoff'] and due[key] > 0)
    aged = any((date.fromisoformat(head['cutoff']) - date.fromisoformat(day)).days >= 30
               for day, _, _ in options)
    chosen = select(options, cap, SIGNED and head['plan'] == 'aid' and aged)
    result = {'pay/'+options[i][1]: options[i][2] for i in chosen}
    result['unused'] = cap - sum(result.values())
    return result
'''
alternate = [('''    def rank(ids):
        return (0 if priority else -len(ids), ids)
    choices = {0: ()}
    for index, (_, _, value) in enumerate(candidates):
        for used, ids in list(choices.items()):
            total = used + value
            new = ids + (index,)
            if total <= cap and (total not in choices or rank(new) < rank(choices[total])):
                choices[total] = new
    return choices[max(choices)]''', '''    from functools import lru_cache
    @lru_cache(None)
    def best(i, cash):
        if i == len(candidates):
            return (0, 0, ())
        skip = best(i+1, cash)
        amount = candidates[i][2]
        if amount > cash:
            return skip
        used, count, ids = best(i+1, cash-amount)
        take = (used-amount, count-int(not priority), (i,)+ids)
        return min(take, skip)
    return best(0, cap)[2]''')]
book = dict(op='run', plan='aid', cutoff='2026-07-01', cap=120, lines=[
    ['D','2026-06-21','payable',False,20,None,[]],
    ['A','2026-06-01','payable',False,-230,-100,[['P1','failed',20]]],
    ['B','2026-06-10','payable',False,80,None,[['P2','processing',20]]],
    ['C','2026-06-11','payable',False,40,None,[]]])
packed = """{"group":"aid","asof":"2026-07-01","limit":120,"bills":[
["D","2026-06-21","P",0,20,"-",[]],
["A","2026-06-01","P",0,-230,-100,[["P1","F",20]]],
["B","2026-06-10","P",0,80,"-",[["P2","W",20]]],
["C","2026-06-11","P",0,40,"-",[]]]}"""
original = {'pay/B':60, 'pay/C':40, 'pay/D':20}
final_open = {'pay/A':100, 'pay/D':20}
action = dict(op='hold', line='D')
after = {'pay/B':60,'pay/C':40,'unused':20}
final = {'pay/A':100,'unused':20}
corruption = ('0 if priority else -len(ids)', '0', 'test_1_book')
tests = [
    (1, 'residuals', 'opening', 'Exclude wrong accounts, blocked or future items and honor explicit zero second amounts.', """
        lines = [['A','2026-06-01','receivable',False,120,None,[]],
                 ['B','2026-07-02','payable',False,120,None,[]],
                 ['C','2026-06-20','payable',True,120,None,[]],
                 ['D','2026-06-11','payable',False,120,0,[]],
                 ['E','2026-07-01','payable',False,30,100,[['K','succeeded',25]]]]
        self.post(body=dict(OTHER, lines=lines))
        self.assertEqual(self.read(), {'pay/E':75,'unused':45})
    """),
    (1, 'whole_run', 'opening', 'Find a global exact fit and break equal selections by date then identifier.', """
        lines = [[f'R{i:02}','2026-06-30','payable',False,27,None,[]] for i in range(36,0,-1)]
        lines.append(['large','2026-06-01','payable',False,101,None,[]])
        self.post(body=dict(OTHER, cap=108, lines=lines))
        self.assertEqual(self.read(), {'pay/R01':27,'pay/R02':27,'pay/R03':27,'pay/R04':27})
    """),
    (2, 'bank_failure', 'incident', 'Reoptimize on failed payments, capacity changes and block release.', """
        self.post()
        self.post('x', ACTION)
        self.post('fail', dict(op='failed', bank='P2'))
        self.assertEqual(self.read(), {'pay/B':80,'pay/C':40})
        self.post('y', dict(op='resize', cap=60))
        self.assertEqual(self.read(), {'pay/C':40,'unused':20})
        self.post('z', dict(op='free', line='D'))
        self.assertEqual(self.read(), {'pay/C':40,'pay/D':20})
        with self.assertRaises(ValueError):
            self.post('again', dict(op='failed', bank='P2'))
    """),
    (4, 'age_limit', 'signed', 'Twenty-nine days is too recent for payment priority.', """
        self.post(body=dict(BOOK, cutoff='2026-06-30'))
        self.assertEqual(self.read(), ORIGINAL)
        self.post('x', ACTION)
        self.assertEqual(self.read(), AFTER)
    """),
]
