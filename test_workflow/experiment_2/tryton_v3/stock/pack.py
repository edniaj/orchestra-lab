"""Cold store dispatch. Each control patches pinned Tryton sources in memory."""

import textwrap

CORE = "trytond/modules/stock/move.py"
LOTS = "trytond/modules/stock_lot/stock.py"
SLED = "trytond/modules/stock_lot_sled/stock.py"

BRIEFS = [
    "Our cold store keeps sending the longest-lived rolls first. Make scanner reservations pick the first usable lot to expire, including partial orders. Keep the office flow working.",
    "The dispatch sheet has both named and open requests. Protect the named bookings and apply the new delivery promise. We cannot substitute a rejected lot.",
    "Resolve the transfer and dashboard incidents before opening the second bay. Check what was actually reserved, including repeats and mixed units.",
    "The migration reconciliation turned up older unlabelled commitments. Honour those on the same reservation path and close out the release with evidence.",
]

UPDATES = [
    {"dispatch/cold-store.md": """# Cold store · issue desk

Handhelds send the existing stock move assignment request with transaction
context stock_fefo=true. For now they only send products stocked by lot.
Office staff omit it or send false and expect normal behaviour.

A dated lot is usable through the earlier of shelf life and expiry. Either
date may be absent. Never take yesterday's stock, even against an overdue
order. Among accessible bins pick the earliest remaining date first,
including lots good through today. For equal dates follow normal bin order
(source first), then lowest lot record ID within the bin. Undated lots go
last. Stock without a lot and lots marked inactive cannot be picked.

Save the actual source and lot of each reservation. Keep any unfilled
quantity on the original draft and return the usual incomplete result.
Even consumables need real labelled stock on these handhelds.
"""},
    {"dispatch/bookings.md": """# Delivery contracts · booking desk

A request with a lot number is a firm booking. In every scanner batch take
all firm bookings first, then open requests. Respect sheet order within
each group. A short firm request stays on its lot. Use remaining stock for
other rows even if the batch cannot complete. The scanner may submit the
ordinary product breakdown, or product and lot, sometimes including company
just after product. Keep the requested breakdown.

Life must cover the later of the company's current day and each row's
planned day, plus stock_fefo_days in the scanner context (whole days, zero
if omitted). A blank planned day means today. The last valid day counts.
This also applies to firm requests. There is no arbitrary expiry for
undated lots. If a promise runs beyond the calendar only those qualify.
"""},
    {"dispatch/incident-log.md": """# Bay opening · incidents from acceptance

* 812. Two transfers share a source. Each row excludes its own destination.
  A bin excluded for the first row should still supply the next. A row
  restricted to its source must never pull from a child.
* 824. Planner drill-down sends forecast, stock_date_start, stock_date_end,
  stock_invert and stock_destinations. The scanner still needs actual stock
  as of today, after outgoing assignments. No draft receipts or forecast
  amounts. Keep the planner settings intact on return.
* 835. Rolls are received in metres but requested in metres or centimetres.
  Each saved split must carry the order's unit and convert back to the same
  physical amount. Replaying outstanding rows must never assign stock twice.
  A combined batch may include both companies. Never borrow across them.
"""},
    {"dispatch/legacy-balance.md": """# Cutover reconciliation · signed off

The old office sometimes assigned without a lot. Within each company, bin,
product and other requested dimensions, net the unlabelled balance including
such reservations. A positive balance still cannot supply the scanner.

Before any new bookings, cover a negative balance once against today's
usable, active labelled stock in that bin, earliest expiry first with the
normal ties. Cover across lots if necessary. Ignore new delivery promises
in this calculation. Never carry a deficit into another bin. Apply normal
booking rules to the remainder. Use physical stock units throughout.
Leave old moves unchanged. This is a reservation calculation, no adjustment
postings or new lots.
"""},
]

# In the reference the signed anonymous balance is debited in FEFO order.
# The alternative retains a capped balance in reverse order instead.
DEBIT = """
        for bucket, keys in buckets.items():
            owed = max(0, -quantities.get(bucket, 0))
            for key in sorted(keys, key=order):
                held = min(owed, result[key])
                result[key] -= held
                owed -= held
"""
CAP = """
        for bucket, keys in buckets.items():
            room = sum(result[key] for key in keys)
            room = max(0, room + min(0, quantities.get(bucket, 0)))
            for key in sorted(keys, key=order, reverse=True):
                result[key] = min(result[key], room)
                room -= result[key]
"""

POLICY = '''
    @classmethod
    def assign_try(cls, moves, with_childs=True, grouping=('product',)):
        if not Transaction().context.get('stock_fefo'):
            return super().assign_try(moves, with_childs, grouping)
        with Transaction().set_context(
                _lot_pick=True, forecast=False, stock_date_start=None,
                stock_destinations=None, stock_invert=False):
            return super().assign_try(moves, with_childs, grouping)

    @staticmethod
    def _last_usable(lot):
        dates = [day for day in (
            lot.shelf_life_expiration_date, lot.expiration_date) if day]
        return min(dates) if dates else None

    @classmethod
    def _reservation_stock(cls, quantities, grouping, today):
        quantities = super()._reservation_stock(quantities, grouping, today)
        if not Transaction().context.get('_lot_pick'):
            return quantities
        pos = grouping.index('lot') + 1
        Lot = Pool().get('stock.lot')
        lots = {lot.id: lot for lot in Lot.browse(
                list({key[pos] for key in quantities if key[pos]}))}
        result = {}
        buckets = {}
        for key, amount in quantities.items():
            lot = lots.get(key[pos])
            if not lot or not lot.active or amount <= 0:
                continue
            expiry = cls._last_usable(lot)
            if expiry and expiry < today:
                continue
            result[key] = amount
            bucket = key[:pos] + (None,) + key[pos + 1:]
            buckets.setdefault(bucket, []).append(key)

        def order(key):
            day = cls._last_usable(lots[key[pos]])
            return (day is None, day, key[pos])
{balance}
        return result

    def sort_quantities(self, quantities, locations, grouping):
        rows = super().sort_quantities(quantities, locations, grouping)
        context = Transaction().context
        if not context.get('_lot_pick'):
            return rows
        pos = grouping.index('lot') + 1
        Date = Pool().get('ir.date')
        with Transaction().set_context(company=self.company.id):
            today = Date.today()
        due = max(self.planned_date or today, today).toordinal()
        due += context.get('stock_fefo_days', 0)
        rank = {loc.id: n for n, loc in enumerate(locations)}
        Lot = Pool().get('stock.lot')
        dates = {lot.id: self._last_usable(lot) for lot in Lot.browse(
                list({key[pos] for key, qty in rows}))}

        def eligible(row):
            day = dates[row[0][pos]]
            return day is None or day.toordinal() >= due

        def priority(row):
            key, qty = row
            day = dates[key[pos]]
            return (day is None, day, rank[key[0]], key[pos])
        return sorted(filter(eligible, rows), key=priority)

'''

BOOK = '''
        if Transaction().context.get('_lot_pick'):
            if 'lot' not in grouping:
                grouping += ('lot',)
            moves = sorted(moves, key=lambda move: move.lot is None)
            return super().assign_try(moves, with_childs, grouping)
'''


def change(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Pinned source does not have a unique {old!r}")
    return text.replace(old, new)


def solution(sources, alternative=False):
    core = change(sources[CORE],
        "if self.product.consumable and self.from_location.type != 'view':",
        """if (self.product.consumable and self.from_location.type != 'view'
                and not Transaction().context.get('_lot_pick')):""")
    core = change(core, "        def get_key(move, location_id):",
        """                pblc[company.id] = cls._reservation_stock(
                    pblc[company.id], grouping, stock_date_end)

        def get_key(move, location_id):""")
    core = change(core, '    def _assign_try_lock(',
        """    def _reservation_stock(cls, quantities, grouping, today):
        return quantities

    @classmethod
    def _assign_try_lock(""")
    core = change(core, "                    child_locations[move.from_location] = childs",
        "                    child_locations[move.from_location] = childs"
        "\n                childs = list(childs)")
    book = BOOK
    if alternative:
        book = change(book,
            "            moves = sorted(moves, key=lambda move: move.lot is None)",
            """            booked, open_rows = [], []
            for move in moves:
                (booked if move.lot else open_rows).append(move)
            moves = booked + open_rows""")
    anchor = "        if 'lot' not in grouping:\n            moves_with_lot"
    lots = change(sources[LOTS], anchor, book.lstrip("\n") + anchor)
    policy = POLICY.replace("{balance}", CAP if alternative else DEBIT)
    if alternative:
        policy = change(policy, "        return min(dates) if dates else None",
            "        return min(dates, default=None)")
    sled = change(sources[SLED], "    @classmethod\n    def check_expiration_dates_types(cls):",
        policy + "    @classmethod\n    def check_expiration_dates_types(cls):")
    return {CORE: core, LOTS: lots, SLED: sled}


FIXTURE = '''
from datetime import timedelta, date
from decimal import Decimal
from functools import wraps
from unittest import TestCase

from trytond.modules.company.tests import create_company, set_company
from trytond.pool import Pool
from trytond.tests.test_tryton import with_transaction
from trytond.transaction import Transaction


def warehouse(method):
    @with_transaction()
    @wraps(method)
    def run(self):
        self.company = create_company()
        with set_company(self.company):
            pool = Pool()
            self.today = pool.get('ir.date').today()
            self.Move = pool.get('stock.move')
            self.Lot = pool.get('stock.lot')
            Location = pool.get('stock.location')
            self.supplier, self.main, self.customer = [
                Location.search([('code', '=', code)])[0]
                for code in ('SUP', 'STO', 'CUS')]
            self.bay, = Location.copy(
                [self.main], default={'name': 'Bay B', 'parent': self.main.id})
            self.unit, = pool.get('product.uom').search([('name', '=', 'Meter')])
            Template = pool.get('product.template')
            template = Template(name='Film', type='goods', default_uom=self.unit,
                shelf_life_state='optional', expiration_state='optional')
            template.save()
            self.product = pool.get('product.product')(template=template)
            self.product.save()
            self.serial = 0
            method(self)
    return run


class ColdStore(TestCase):
    def day(self, n):
        return None if n is None else self.today + timedelta(days=n)

    def batch(self, shelf=None, expiry=None):
        self.serial += 1
        lot = self.Lot(product=self.product, number=str(100 - self.serial),
            shelf_life_expiration_date=self.day(shelf),
            expiration_date=self.day(expiry))
        lot.save()
        return lot

    def row(self, amount, lot=None, source=None, target=None, unit=None,
            due=None, company=None):
        company = company or self.company
        move = self.Move(product=self.product, unit=unit or self.unit,
            quantity=amount, lot=lot, company=company, currency=company.currency,
            unit_price=Decimal(1), planned_date=due,
            from_location=source or self.main, to_location=target or self.customer)
        move.save()
        return move

    def receive(self, lot, amount, bin=None, company=None):
        receipt = self.row(amount, lot, self.supplier, bin or self.main,
            company=company)
        self.Move.do([receipt])
        return receipt

    def scan(self, *rows, grouping=('product',), children=True, **options):
        with Transaction().set_context(stock_fefo=True, **options):
            return self.Move.assign_try(list(rows),
                grouping=grouping, with_childs=children)

    def orders(self):
        return self.Move.search([('to_location', '=', self.customer.id)],
            order=[('id', 'ASC')])
'''

PUBLIC = FIXTURE + '''
    @warehouse
    def test_office_partial_assignment(self):
        self.receive(self.batch(5), 2)
        demand = self.row(3)
        self.assertFalse(self.Move.assign_try([demand]))
        self.assertEqual([(m.state, m.quantity, m.lot) for m in self.orders()],
            [('draft', 1, None), ('assigned', 2, None)])
'''

CASES = [
    (1, "first_date", "Choose the earlier lot date across bins, inclusive of today.", """
late, first, middle = self.batch(4), self.batch(8, 0), self.batch(1, 12)
self.receive(late, 5)
self.receive(middle, 4)
self.receive(first, 3, self.bay)
demand = self.row(4)
self.assertTrue(self.scan(demand))
self.assertEqual([(m.lot, m.quantity, m.from_location) for m in self.orders()],
    [(first, 3, self.bay), (middle, 1, self.main)])
"""),
    (1, "ties", "Date before bin, then source first and ascending lot id, undated last.", """
unknown, child, low, high = self.batch(), self.batch(4), self.batch(4), self.batch(None, 4)
for lot in (unknown, high, low):
    self.receive(lot, 1)
self.receive(child, 1, self.bay)
self.assertTrue(self.scan(self.row(4)))
self.assertEqual([m.lot for m in self.orders()], [low, high, child, unknown])
"""),
    (1, "quarantine", "Do not use expired, inactive or unlabelled inventory, even on overdue requests.", """
old, held, valid = self.batch(6, -1), self.batch(0), self.batch(5)
for lot in (old, held, None, valid):
    self.receive(lot, 2)
self.Lot.write([held], {'active': False})
demand = self.row(5, due=self.day(-5))
self.assertFalse(self.scan(demand))
self.assertEqual([(m.state, m.quantity, m.lot) for m in self.orders()],
    [('draft', 3, None), ('assigned', 2, valid)])
"""),
    (1, "consumable", "Never force a scanner assignment for an uncovered consumable.", """
self.product.template.__class__.write([self.product.template], {'consumable': True})
self.assertTrue(self.product.consumable)
demand = self.row(1)
self.assertFalse(self.scan(demand))
self.assertEqual(demand.state, 'draft')
"""),
    (1, "office", "False scanner flag preserves default assignment and named requests.", """
early, late = self.batch(2), self.batch(4)
self.receive(late, 4)
self.receive(early, 1, self.bay)
open_row, named = self.row(2), self.row(1, late)
with Transaction().set_context(stock_fefo=False):
    self.assertTrue(self.Move.assign_try([open_row, named]))
self.assertEqual([(m.from_location, m.lot) for m in self.orders()],
    [(self.main, None), (self.main, late)])
"""),
    (2, "bookings", "Prioritize named bookings in an explicitly lot-grouped batch.", """
early, late = self.batch(1), self.batch(3)
self.receive(early, 2)
self.receive(late, 2)
first, booked, second = self.row(1), self.row(2, early), self.row(2)
self.assertFalse(self.scan(first, booked, second, grouping=('product', 'lot')))
self.assertEqual([(m.state, m.lot, m.quantity) for m in self.orders()],
    [('assigned', late, 1), ('assigned', early, 2), ('draft', None, 1),
        ('assigned', late, 1)])
"""),
    (2, "promised", "A lot valid on the delivery date can still miss the extra promised life. Preserve the rejected booking and use other stock.", """
short, long = self.batch(4), self.batch(5)
self.receive(short, 3)
self.receive(long, 2)
named = self.row(2, short, due=self.day(3))
later = self.row(2, due=self.day(3))
now = self.row(2)
self.assertFalse(self.scan(named, later, now, stock_fefo_days=2))
self.assertEqual([(m.state, m.lot) for m in self.orders()],
    [('draft', short), ('assigned', long), ('assigned', short)])
"""),
    (2, "grouping", "A named shortage stays a draft for that lot under additional grouping.", """
a, b = self.batch(1), self.batch(3)
self.receive(a, 2)
self.receive(b, 5)
x, y = self.row(1), self.row(3, a)
self.assertFalse(self.scan(x, y, grouping=('product', 'company', 'lot')))
self.assertEqual([(m.state, m.quantity, m.lot) for m in self.orders()],
    [('assigned', 1, b), ('draft', 1, a), ('assigned', 2, a)])
"""),
    (2, "horizon", "Only undated lots qualify when the promised life exceeds the calendar.", """
dated, unknown = self.batch(9), self.batch()
self.receive(dated, 4)
self.receive(unknown, 1)
self.assertTrue(self.scan(self.row(1, due=date.max), stock_fefo_days=1))
self.assertEqual(self.orders()[0].lot, unknown)
"""),
    (3, "transfer", "Destination exclusions must be per row for shared stock locations.", """
a, b = self.batch(2), self.batch(1)
self.receive(a, 1)
self.receive(b, 1, self.bay)
transfer = self.row(1, target=self.bay)
dispatch = self.row(1)
self.assertTrue(self.scan(transfer, dispatch))
self.assertEqual((transfer.lot, dispatch.lot, dispatch.from_location),
    (a, b, self.bay))
"""),
    (3, "planner", "Ignore forecast and report filters for actual reservations and restore context.", """
real, paper = self.batch(4), self.batch(1)
self.receive(real, 2)
self.row(5, paper, self.supplier, self.main, due=self.today)
demand = self.row(3)
with Transaction().set_context(forecast=True, stock_date_start=self.day(1),
        stock_date_end=self.day(4), stock_invert=True,
        stock_destinations=[self.customer.id]):
    before = dict(Transaction().context)
    self.assertFalse(self.scan(demand))
    self.assertEqual(dict(Transaction().context), before)
self.assertEqual([(m.lot, m.quantity) for m in self.orders()], [(None, 1), (real, 2)])
"""),
    (3, "units", "Persist the split in order units and prevent double assignment on retry.", """
cm, = Pool().get('product.uom').search([('name', '=', 'Centimeter')])
a, b = self.batch(1), self.batch(3)
self.receive(a, 1.5)
self.receive(b, 1)
small, large = self.row(175, unit=cm), self.row(1)
self.assertFalse(self.scan(small, large))
expected = [('assigned', a, 150, cm), ('draft', None, 0.25, self.unit),
    ('assigned', b, 25, cm), ('assigned', b, 0.75, self.unit)]
self.assertEqual([(m.state, m.lot, m.quantity, m.unit) for m in self.orders()], expected)
self.assertFalse(self.scan(*self.orders()))
self.assertEqual([(m.state, m.lot, m.quantity, m.unit) for m in self.orders()], expected)
"""),
    (3, "scope", "Restricted requests cannot draw from child bins or another company.", """
a, b = self.batch(1), self.batch(3)
self.receive(a, 2, self.bay)
first = self.row(1)
second_company = create_company('Bay Leasing', self.company.currency)
with set_company(second_company):
    self.receive(b, 2, company=second_company)
    second = self.row(1, company=second_company)
self.assertFalse(self.scan(first, second, children=False))
self.assertEqual((first.state, second.state, second.lot), ('draft', 'assigned', b))
"""),
    (4, "carry", "Deduct an anonymous commitment once across lots before named demands.", """
a, b, c = self.batch(1), self.batch(2), self.batch(5)
for lot in (a, b, c):
    self.receive(lot, 2)
legacy = self.row(3)
self.assertTrue(self.Move.assign_try([legacy]))
count = self.Lot.search([], count=True)
open_row, booked = self.row(2), self.row(2, b)
self.assertFalse(self.scan(open_row, booked))
self.assertEqual([(m.state, m.lot, m.quantity) for m in self.orders()],
    [('assigned', None, 3), ('assigned', c, 2), ('draft', b, 1), ('assigned', b, 1)])
self.assertEqual(self.Lot.search([], count=True), count)
self.assertEqual(self.Move.search([], count=True), 7)
"""),
    (4, "net", "Net anonymous receipts before debiting the oldest active lot in physical units.", """
cm, = Pool().get('product.uom').search([('name', '=', 'Centimeter')])
a, b = self.batch(2), self.batch(5)
for lot in (None, a, b):
    self.receive(lot, 2)
self.assertTrue(self.Move.assign_try([self.row(3)]))
self.assertTrue(self.scan(self.row(200, unit=cm), grouping=('product', 'company')))
self.assertEqual([(m.lot, m.quantity) for m in self.orders()],
    [(None, 3), (a, 100), (b, 100)])
"""),
    (4, "local", "Old debt cannot move bins, nor skip lots unusable only for a new promise.", """
early, later, child = self.batch(0), self.batch(8), self.batch(7)
self.receive(early, 2)
self.receive(later, 2)
self.receive(child, 1, self.bay)
self.assertTrue(self.Move.assign_try([self.row(2)]))
future, now = self.row(2, due=self.day(8)), self.row(1)
self.assertTrue(self.scan(future, now))
self.assertEqual([m.lot for m in self.orders()], [None, later, child])
"""),
]



FAULTS = [
    ('first_date', SLED, 'day.toordinal() >= due', 'day.toordinal() > due'),
    ('quarantine', SLED, 'or not lot.active or', 'or'),
    ('consumable', CORE, "and not Transaction().context.get('_lot_pick')", "and True"),
    ('bookings', LOTS, 'move.lot is None', 'move.lot is not None'),
    ('promised', SLED, "due += context.get('stock_fefo_days', 0)", "due += 0"),
    ('transfer', CORE, '                childs = list(childs)', ''),
    ('planner', SLED, 'stock_invert=False', 'stock_invert=True'),
    ('carry', SLED, 'owed = max(0, -quantities.get(bucket, 0))', 'owed = 0'),
]


def build(sources):
    reference = solution(sources)
    alternate = solution(sources, True)
    hidden = FIXTURE
    facts, names = [], {}
    for stage, name, rule, body in CASES:
        method = f'test_{stage}_{name}'
        names[name] = method
        hidden += f'\n    @warehouse\n    def {method}(self):\n'
        hidden += textwrap.indent(body.strip(), '        ') + '\n'
        facts.append(dict(test=method, stage=stage, until=4,
            source=next(iter(UPDATES[stage - 1])), rule=rule))
    return dict(
        title='Cold store dispatch and lot reservations',
        briefs=BRIEFS, updates=UPDATES, db_modules=['stock_lot_sled'],
        starter={'public/test_office.py': PUBLIC},
        hidden={'hidden/test_dispatch.py': hidden}, facts=facts,
        reference=reference, alternate=alternate,
        mutants=[{path: change(reference[path], old, bad)}
            for _, path, old, bad in FAULTS],
        mutant_tests=[names[name] for name, *_ in FAULTS])

