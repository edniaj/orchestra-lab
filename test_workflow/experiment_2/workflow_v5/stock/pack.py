"""Selective cycle counting and bin reconciliation in the installed Tryton modules."""
import textwrap

CORE = 'trytond/modules/stock/inventory.py'
LOTS = 'trytond/modules/stock_lot/stock.py'

BRIEFS = [
    'Give our fabric warehouse a cycle count for selected lots. We need reliable sheets even for bins where the system says nothing is left.',
    'The handheld team has signed off on recounts. Apply their scan rules to the count wizard and keep ordinary annual counts working.',
    'Last night a delivery arrived between printing and posting. Enforce the controller’s sign-off rules across the whole batch.',
    'Aisle checks showed that many losses were rolls shelved in the wrong bin. Balance those discrepancies when closing the sheets together.',
]

UPDATES = [
    {'warehouse/count-order.md': """# Cycle count order · fabric stores

The inventory desk sends stock_cycle_lots in the transaction context.
It contains existing lot IDs. Omitted or None means the usual annual
inventory everywhere. An empty list selects nothing. Repeats count once.

For each draft stock.inventory, Complete Lines must give us one line for
each selected active lot of non-consumable goods, even at zero stock. Keep
the actual count and row identity when refreshing an existing line. Never
alter unrelated lines. With fill=False only refresh existing selected
lines. The desk can send several sheets at once.

Expected quantities are physical stock in product default units at close
of the sheet date, up to and including today. Use posted moves in that
company and that exact bin, including expired stock. Ignore assignments,
drafts and any planner settings for forecast, date range, destinations,
inversion or reserved stock. Leave those settings intact for the caller.
"""},
    {'warehouse/handheld.md': """# Handheld count ticket · scanner team

After completing the sheets, our operator opens stock.inventory.count.
In cycle mode the quantity step accepts a lot scan only. It must find one
existing selected line for that lot on this draft sheet. Product scans,
unlisted or ineligible lots and missing or ambiguous matches raise
stock.exceptions.InventoryValidationError without creating anything.

The Add button records an absolute reading. Replace earlier readings,
including with zero. The optional stock_cycle_unit context value is the
ID of the reading unit. Otherwise the product default unit applies.
Convert to the line unit with normal Tryton rounding. Reject negative
readings, incompatible unit categories (even for zero) and submissions
for another sheet or lot with the same validation error before writing.
The terminal sends the scanned lot again with each Add. Return to search.
Annual counts still add readings as before.
"""},
    {'finance/count-close.md': """# Sign-off after late deliveries

Confirm in cycle mode closes each submitted draft, considering only
selected eligible lots. A sheet must contain exactly one line per such
lot. Reject overlapping sheets for the same company, bin and count date.
Recheck every selected expected quantity against the same physical basis
used to print it, even on blank lines. Stale or incomplete sheets and
overlaps raise stock.exceptions.InventoryValidationError. Validate the
entire batch before saving any movements or changing sheets. No silent
refresh. Operators can explicitly refresh and submit again.

For selected lines apply the normal empty quantity policy. Keep means
leave alone, Empty counts as zero, no policy means reject a blank reading.
Ignore unrelated lines, even if counted or left blank. Post differences
through lost and found, carrying the lot, date, line origin, company and
default unit. Retrying a closed sheet must never post twice.
"""},
    {'finance/bin-adjustments.md': """# Final correction · misplaced rolls

When confirming several cycle sheets together, correct misplacements
before posting any remaining losses and gains. Only match the same
company, sheet date, product and lot. Compare rounded discrepancies
in product default units.

For each shortage (book exceeds count), move as much as possible directly
from its bin to bins with a surplus. Process shortages in ascending bin
record ID and fill surpluses in ascending bin record ID, regardless of
submission order. Post one done stock.move per matched pair with the
shortage line as origin. Split across bins when needed. Post each
remaining loss or gain once through lost and found against its own line.
Keep the date, lot, unit and company on every move. Never revalue the
original expected or counted figures on these sheets. No zero postings.
"""},
]

FIXTURE = '''
from datetime import timedelta
from decimal import Decimal
from functools import wraps
from unittest import TestCase

from trytond.modules.company.tests import create_company, set_company
from trytond.modules.stock.exceptions import InventoryValidationError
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
            self.Inventory = pool.get('stock.inventory')
            self.Line = pool.get('stock.inventory.line')
            self.Move = pool.get('stock.move')
            self.Lot = pool.get('stock.lot')
            self.Location = pool.get('stock.location')
            self.Count = pool.get('stock.inventory.count', type='wizard')
            self.supplier, self.rack, self.customer = [
                self.Location.search([('code', '=', code)])[0]
                for code in ('SUP', 'STO', 'CUS')]
            self.extra = self.bin('Overflow')
            self.meter = self.unit('Meter')
            self.fabric = self.product('Canvas')
            self.a = self.lot('A')
            self.b = self.lot('B')
            method(self)
    return run


class CycleCount(TestCase):
    def unit(self, name):
        return Pool().get('product.uom').search([('name', '=', name)])[0]

    def product(self, name, consumable=False):
        template = Pool().get('product.template')(name=name, type='goods',
            default_uom=self.meter, consumable=consumable,
            shelf_life_state='optional', expiration_state='optional')
        template.save()
        product = Pool().get('product.product')(template=template)
        product.save()
        return product

    def bin(self, name):
        loc, = self.Location.copy([self.rack],
            default={'name': name, 'parent': self.rack.id})
        return loc

    def lot(self, number, product=None):
        lot = self.Lot(product=product or self.fabric, number=number)
        lot.save()
        return lot

    def post(self, lot, amount, bin=None, days=0, unit=None, state='done',
            company=None):
        company = company or self.company
        source, target = self.supplier, bin or self.rack
        if amount < 0:
            source, target = target, self.customer
        day = self.today + timedelta(days=days)
        move = self.Move(product=lot.product if lot else self.fabric,
            lot=lot, unit=unit or self.meter, quantity=abs(amount),
            unit_price=Decimal(1), currency=company.currency, company=company,
            from_location=source, to_location=target, planned_date=day)
        if state == 'done':
            move.effective_date = day
        move.save()
        if state == 'done':
            self.Move.do([move])
        elif state == 'assigned':
            self.Move.assign([move])
        return move

    def mode(self, *lots, **options):
        return Transaction().set_context(
            stock_cycle_lots=[lot.id for lot in lots], **options)

    def sheet(self, bin=None, days=0, policy=None, company=None):
        sheet = self.Inventory(location=bin or self.rack,
            company=company or self.company, date=self.today + timedelta(days=days),
            empty_quantity=policy)
        sheet.save()
        return sheet

    def entry(self, sheet, lot, expected, count=None):
        line = self.Line(inventory=sheet, product=lot.product, lot=lot,
            expected_quantity=expected, quantity=count)
        line.save()
        return line

    def rows(self, sheet):
        return list(self.Inventory(sheet.id).lines)

    def wizard(self, sheet, item, reading=None, target=None):
        with Transaction().set_context(active_model='stock.inventory',
                active_id=sheet.id, active_ids=[sheet.id]):
            session, _, _ = self.Count.create()
            wizard = self.Count(session)
            wizard.search.search = item
            if target is None:
                values = wizard.default_quantity(['line', 'quantity', 'unit', 'product'])
                target = self.Line(values['line'])
            if reading is not None:
                wizard.quantity.line = target
                wizard.quantity.product = target.product
                wizard.quantity.unit = target.unit
                wizard.quantity.quantity = reading
                self.assertEqual(wizard.transition_add(), 'search')
            return self.Line(target.id)

    def posted(self):
        return self.Move.search([('origin', 'like', 'stock.inventory.line,%')],
            order=[('id', 'ASC')])

    def postings(self):
        return [(m.from_location, m.to_location, m.quantity, m.lot, m.origin)
            for m in self.posted()]
'''

PUBLIC = FIXTURE + '''
    @warehouse
    def test_annual_inventory(self):
        self.post(self.a, 3)
        self.post(self.b, 4, self.extra)
        sheet = self.sheet()
        with Transaction().set_context(stock_cycle_lots=None):
            self.Inventory.complete_lines([sheet])
            line, = self.rows(sheet)
            self.assertEqual((line.lot, line.expected_quantity), (self.a, 3))
            self.wizard(sheet, self.a, 1)
            self.assertEqual(self.wizard(sheet, self.a, 1).quantity, 2)
        self.Inventory.confirm([sheet])
        self.assertEqual(self.postings(), [
            (self.rack, self.rack.lost_found_used, 1, self.a, line)])
'''


def change(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f"Expected one occurrence of {before!r}")
    return source.replace(before, after)


SHEETS = '''
    @classmethod
    def _cycle_keys(cls):
        return None

    def _cycle_balances(self, keys):
        Product = Pool().get('product.product')
        with Transaction().set_context(
                company=self.company.id, stock_date_end=self.date,
                stock_date_start=None, forecast=False, stock_assign=False,
                stock_destinations=None, stock_invert=False):
            actual = Product.products_by_location(
                [self.location.id], grouping=self.grouping())
        return {key: actual.get((self.location.id,) + key, 0.0)
            for key in keys}

    @classmethod
    def _cycle_fill(cls, inventories, keys, fill):
        Line = Pool().get('stock.inventory.line')
        create, writes = [], []
        for sheet in inventories:
            if sheet.state != 'draft':
                continue
            amounts = sheet._cycle_balances(keys)
            found = set()
            for line in sheet.lines:
                key = line.unique_key
                if key in amounts:
                    found.add(key)
                    values = line.update_values4complete(amounts[key])
                    if values:
                        writes.extend(([line], values))
            if fill:
                for key in sorted(keys - found):
                    values = Line.create_values4complete(sheet, amounts[key])
                    values.update(zip(cls.grouping(), key))
                    create.append(values)
        if writes:
            Line.write(*writes)
        if create:
            Line.create(create)

    @classmethod
    def _cycle_moves(cls, inventories, keys):
        groups = defaultdict(lambda: ([], []))
        visited = set()
        for sheet in inventories:
            stamp = sheet.company.id, sheet.date, sheet.location.id
            if stamp in visited:
                raise InventoryValidationError('Overlapping counts')
            visited.add(stamp)
            balances = sheet._cycle_balances(keys)
            for line in sheet.lines:
                key = line.unique_key
                if key not in keys:
                    continue
                if key not in balances:
                    raise InventoryValidationError('Duplicate lot')
                expected = balances.pop(key)
                if line.unit.round(expected - line.expected_quantity):
                    raise InventoryValidationError('Refresh the count first')
                move = line.get_move()
                if move:
                    pair = groups[sheet.company.id, sheet.date, key]
                    pair[move.to_location == sheet.location].append(move)
            if balances:
                raise InventoryValidationError('Incomplete sheet')
        moves = []
        for losses, gains in groups.values():
            losses.sort(key=lambda m: m.from_location.id)
            gains.sort(key=lambda m: m.to_location.id)
            moves.extend(cls._cycle_balance(losses, gains))
        return moves

    @classmethod
    def _cycle_transfer(cls, loss, gain):
        amount = min(loss.quantity, gain.quantity)
        transfer = loss.origin.get_move()
        transfer.to_location = gain.to_location
        transfer.quantity = amount
        loss.quantity = loss.unit.round(loss.quantity - amount)
        gain.quantity = gain.unit.round(gain.quantity - amount)
        return transfer

    @classmethod
    def _cycle_balance(cls, losses, gains):
'''

# One control traverses sorted lists with two indices. The other processes
# each source against the remaining destination queue.
MATCH = '''        i = j = 0
        while i < len(losses) and j < len(gains):
            loss, gain = losses[i], gains[j]
            yield cls._cycle_transfer(loss, gain)
            if not loss.quantity:
                i += 1
            if not gain.quantity:
                j += 1
        yield from losses[i:]
        yield from gains[j:]
'''

MATCH_ALT = '''        from collections import deque
        open_gains = deque(gains)
        for loss in losses:
            while open_gains and loss.quantity:
                gain = open_gains[0]
                yield cls._cycle_transfer(loss, gain)
                if not gain.quantity:
                    open_gains.popleft()
            if loss.quantity:
                yield loss
        yield from open_gains
'''

SELECTION = '''
    @classmethod
    def _cycle_keys(cls):
        ids = Transaction().context.get('stock_cycle_lots')
        if ids is None:
            return super()._cycle_keys()
        Lot = Pool().get('stock.lot')
        return {(lot.product.id, lot.id) for lot in Lot.browse(sorted(set(ids)))
            if lot.active and lot.product.type == 'goods'
            and not lot.product.consumable}

'''

SELECTION_ALT = '''
    @classmethod
    def _cycle_keys(cls):
        ids = Transaction().context.get('stock_cycle_lots')
        if ids is None:
            return super()._cycle_keys()
        Lot = Pool().get('stock.lot')
        lots = Lot.search([('id', 'in', ids), ('active', '=', True)])
        result = set()
        for lot in lots:
            if lot.product.type == 'goods' and not lot.product.consumable:
                result.add((lot.product.id, lot.id))
        return result

'''

SCANNER = '''
    def _cycle_line(self):
        from trytond.modules.stock.exceptions import InventoryValidationError
        keys = self.record._cycle_keys()
        if keys is None:
            return
        Lot = Pool().get('stock.lot')
        lot = self.search.search
        if isinstance(lot, Lot) and self.record.state == 'draft':
            key = lot.product.id, lot.id
            if key in keys:
                lines = [l for l in self.record.lines if l.unique_key == key]
                if len(lines) == 1:
                    return lines[0]
        raise InventoryValidationError('Scan a lot on this count sheet')

    def transition_add(self):
        from trytond.modules.stock.exceptions import InventoryValidationError
        line = self._cycle_line()
        if line is None:
            return super().transition_add()
        Unit = Pool().get('product.uom')
        unit = Transaction().context.get('stock_cycle_unit')
        unit = Unit(unit) if unit else line.unit
        qty = self.quantity.quantity
        if (line != self.quantity.line or qty is None or qty < 0
                or unit.category != line.unit.category):
            raise InventoryValidationError('Invalid cycle count reading')
        line.quantity = Unit.compute_qty(unit, qty, line.unit)
        line.save()
        return 'search'

'''


def solution(sources, alternate=False):
    core = sources[CORE]
    anchor = '    @classmethod\n    @ModelView.button\n    def complete_lines('
    core = change(core, anchor, SHEETS + (MATCH_ALT if alternate else MATCH) + '\n' + anchor)
    core = change(core, '        grouping = cls.grouping()', '''        keys = cls._cycle_keys()
        if keys is not None:
            return cls._cycle_fill(inventories, keys, fill)
        grouping = cls.grouping()''')
    start = core.index('        moves = []\n        for inventory in inventories:')
    end = core.index('        if moves:\n            Move.save(moves)', start)
    standard = core[start:end]
    core = change(core, standard, '''        scope = cls._cycle_keys()
        if scope is not None:
            moves = cls._cycle_moves(inventories, scope)
        else:
''' + textwrap.indent(standard, '    '))
    anchor = 'class Inventory(metaclass=PoolMeta):\n    __name__ = \'stock.inventory\'\n'
    lots = change(sources[LOTS], anchor, anchor + (SELECTION_ALT if alternate else SELECTION))
    anchor = '    def default_quantity(self, fields):\n'
    lots = change(lots, anchor, SCANNER + anchor + '''        line = self._cycle_line()
        if line is not None:
            return dict(line=line.id, product=line.product.id, unit=line.unit.id)
''')
    return {CORE: core, LOTS: lots}


CASES = [
    (1, 'selection', 'Deduplicate selected active lots and include a zero balance, excluding inactive, consumable and unlabelled stock.', '''
inactive = self.lot('Held')
spare = self.lot('Tape', self.product('Tape', consumable=True))
for lot in (self.a, inactive, spare, None):
    self.post(lot, 3)
self.Lot.write([inactive], {'active': False})
sheet = self.sheet()
with self.mode(self.b, inactive, self.a, self.b, spare):
    self.Inventory.complete_lines([sheet])
    self.Inventory.complete_lines([sheet])
self.assertCountEqual([(l.lot, l.expected_quantity, l.quantity)
    for l in self.rows(sheet)], [(self.a, 3, None), (self.b, 0, None)])
'''),
    (1, 'refresh', 'Scoped refresh preserves unrelated lines and readings. An empty list updates nothing.', '''
self.post(self.a, 6)
self.post(self.b, 4)
other = self.lot('Shelved')
sheet = self.sheet()
a = self.entry(sheet, self.a, 2, 1.5)
b = self.entry(sheet, self.b, 17, 0)
with self.mode():
    self.Inventory.complete_lines([sheet])
self.assertEqual(self.Line(a.id).expected_quantity, 2)
with self.mode(self.a, other):
    self.Inventory.complete_lines([sheet], fill=False)
self.assertCountEqual([(l.id, l.expected_quantity, l.quantity)
    for l in self.rows(sheet)], [(a.id, 6, 1.5), (b.id, 17, 0)])
'''),
    (1, 'ledger', 'Use physical quantities despite planner context, reservations, siblings, expired lots and drafts.', '''
self.post(self.a, 450, unit=self.unit('Centimeter'))
self.post(self.a, 8, self.extra)
self.post(self.a, -1, state='assigned')
self.post(self.a, 5, state='draft')
self.Lot.write([self.a], {'expiration_date': self.today - timedelta(days=1)})
rack, child = self.sheet(), self.sheet(self.extra)
with self.mode(self.a, stock_assign=True, forecast=True, stock_invert=True,
        stock_date_start=self.today + timedelta(days=1), stock_destinations=[self.customer.id],
        stock_date_end=self.today + timedelta(days=3)):
    before = dict(Transaction().context)
    self.Inventory.complete_lines([rack, child])
    self.assertEqual(dict(Transaction().context), before)
self.assertEqual([[l.expected_quantity for l in self.rows(sheet)]
    for sheet in (rack, child)], [[4.5], [8]])
'''),
    (1, 'history', 'Use each sheet date and company when completing a batch.', '''
self.post(self.a, 2, days=-2)
self.post(self.a, 3, days=-1)
self.post(self.a, 7)
old, current = self.sheet(days=-1), self.sheet()
other = create_company('Partner', self.company.currency)
with set_company(other):
    self.post(self.a, 17, company=other)
    rented = self.sheet(company=other)
with self.mode(self.a):
    self.Inventory.complete_lines([old, current, rented])
self.assertEqual([[l.expected_quantity for l in self.rows(sheet)]
    for sheet in (old, current, rented)], [[5], [12], [17]])
'''),
    (2, 'reading', 'Convert absolute scanner readings and replace the prior reading even with zero.', '''
sheet = self.sheet()
line = self.entry(sheet, self.a, 3, 2)
with self.mode(self.a, stock_cycle_unit=self.unit('Centimeter').id):
    scan = self.wizard(sheet, self.a, 175)
    self.assertEqual((scan, scan.quantity), (line, 1.75))
    self.assertEqual(self.wizard(sheet, self.a, 175).quantity, 1.75)
    self.assertEqual(self.wizard(sheet, self.a, 0).quantity, 0)
with self.mode(self.a):
    self.assertEqual(self.wizard(sheet, self.a, 1.25).quantity, 1.25)
'''),
    (2, 'scans', 'Reject product scans, missing or ambiguous rows and excluded lots without creating lines.', '''
sheet = self.sheet()
self.entry(sheet, self.a, 4)
with self.mode(self.a):
    for item in (self.fabric, self.b):
        with self.assertRaises(InventoryValidationError):
            self.wizard(sheet, item)
with self.mode(self.a, self.b):
    with self.assertRaises(InventoryValidationError):
        self.wizard(sheet, self.b)
    self.assertEqual(len(self.rows(sheet)), 1)
    self.entry(sheet, self.a, 2)
    with self.assertRaises(InventoryValidationError):
        self.wizard(sheet, self.a)
'''),
    (2, 'tampered', 'Validate submitted row, quantity and unit category before writing.', '''
sheet, neighbor = self.sheet(), self.sheet(self.extra)
a = self.entry(sheet, self.a, 0, 2)
b = self.entry(sheet, self.b, 0, 3)
c = self.entry(neighbor, self.a, 0, 4)
with self.mode(self.a, self.b):
    for target, qty in [(b, 10), (c, 10), (a, -1)]:
        with self.assertRaises(InventoryValidationError):
            self.wizard(sheet, self.a, qty, target)
    with Transaction().set_context(stock_cycle_unit=self.unit('Kilogram').id):
        with self.assertRaises(InventoryValidationError):
            self.wizard(sheet, self.a, 0, a)
self.assertEqual([self.Line(row.id).quantity for row in (a, b, c)], [2, 3, 4])
'''),
    (3, 'late', 'Reject stale expectations, including blanks, before writing any part of the batch. Allow explicit refresh and retry.', '''
self.post(self.a, 5)
self.post(self.a, 2, self.extra)
first, second = self.sheet(), self.sheet(self.extra, policy='keep')
loss = self.entry(first, self.a, 5, 3)
late = self.entry(second, self.a, 2)
self.post(self.a, 4, self.extra)
with self.mode(self.a):
    with self.assertRaises(InventoryValidationError):
        self.Inventory.confirm([first, second])
    self.assertEqual(self.posted(), [])
    self.assertEqual([self.Inventory(i.id).state for i in (first, second)], ['draft', 'draft'])
    self.assertEqual(self.Line(late.id).expected_quantity, 2)
    self.Inventory.complete_lines([second], fill=False)
    self.Inventory.confirm([first, second])
    self.Inventory.confirm([first, second])
self.assertEqual(self.postings(), [
    (self.rack, self.rack.lost_found_used, 2, self.a, loss)])
self.assertEqual([self.Inventory(i.id).state for i in (first, second)], ['done', 'done'])
'''),
    (3, 'incomplete', 'Reject missing selected rows, duplicate rows, overlapping sheets and unresolved blank readings.', '''
first, second = self.sheet(), self.sheet()
self.entry(first, self.a, 0, 1)
self.entry(second, self.a, 0, 2)
with self.mode(self.a, self.b):
    with self.assertRaises(InventoryValidationError):
        self.Inventory.confirm([first])
with self.mode(self.a):
    with self.assertRaises(InventoryValidationError):
        self.Inventory.confirm([first, second])
    self.entry(second, self.a, 0, 3)
    with self.assertRaises(InventoryValidationError):
        self.Inventory.confirm([second])
    blank = self.sheet(self.extra)
    self.entry(blank, self.a, 0)
    with self.assertRaises(InventoryValidationError):
        self.Inventory.confirm([blank])
self.assertEqual(self.posted(), [])
'''),
    (3, 'policy', 'Respect empty policy and the count date, ignore unrelated readings and preserve expected quantities.', '''
self.post(self.a, 4, days=-1)
self.post(self.a, 3)
sheet = self.sheet(days=-1, policy='empty')
empty = self.entry(sheet, self.a, 4)
other = self.entry(sheet, self.b, 0, 12)
with self.mode(self.a, stock_invert=True, stock_date_start=self.today):
    self.Inventory.confirm([sheet])
self.assertEqual(self.postings(), [
    (self.rack, self.rack.lost_found_used, 4, self.a, empty)])
move, = self.posted()
self.assertEqual((move.state, move.effective_date, move.unit, move.company),
    ('done', sheet.date, self.meter, self.company))
self.assertEqual(self.Line(empty.id).expected_quantity, 4)
self.assertEqual(self.Line(other.id).quantity, 12)
'''),
    (4, 'split', 'Resolve shortages in bin ID order, split across destinations, and keep only the unmatched gain.', '''
third, fourth = self.bin('North'), self.bin('South')
self.post(self.a, 4)
self.post(self.a, 4, self.extra)
d, c, b, a = [self.sheet(loc) for loc in (fourth, third, self.extra, self.rack)]
gain = self.entry(d, self.a, 0, 5)
self.entry(c, self.a, 0, 1.5)
second = self.entry(b, self.a, 4, 2)
first = self.entry(a, self.a, 4, 1)
with self.mode(self.a):
    self.Inventory.confirm([d, b, c, a])
self.assertCountEqual(self.postings(), [
    (self.rack, third, 1.5, self.a, first),
    (self.rack, fourth, 1.5, self.a, first),
    (self.extra, fourth, 2, self.a, second),
    (fourth.lost_found_used, fourth, 1.5, self.a, gain)])
for move in self.posted():
    self.assertEqual((move.state, move.unit, move.company, move.effective_date),
        ('done', self.meter, self.company, self.today))
self.assertEqual([(self.Line(line.id).expected_quantity, self.Line(line.id).quantity)
    for line in (first, second, gain)], [(4, 1), (4, 2), (0, 5)])
'''),
    (4, 'residual', 'Round the residual loss after matching and retain the source line origin.', '''
self.post(self.a, 1)
a, b = self.sheet(), self.sheet(self.extra)
loss = self.entry(a, self.a, 1, 0.7)
self.entry(b, self.a, 0, 0.1)
with self.mode(self.a):
    self.Inventory.confirm([a, b])
self.assertCountEqual(self.postings(), [
    (self.rack, self.extra, 0.1, self.a, loss),
    (self.rack, self.rack.lost_found_used, 0.2, self.a, loss)])
'''),
    (4, 'separation', 'Never match different lots or count dates across bins.', '''
self.post(self.a, 5, days=-1)
a, b, c = self.sheet(days=-1), self.sheet(self.extra, days=-1), self.sheet(self.extra)
loss = self.entry(a, self.a, 5, 0)
self.entry(a, self.b, 0, 0)
self.entry(b, self.a, 0, 0)
wrong_lot = self.entry(b, self.b, 0, 2)
wrong_day = self.entry(c, self.a, 0, 3)
self.entry(c, self.b, 0, 0)
with self.mode(self.a, self.b):
    self.Inventory.confirm([a, b, c])
self.assertCountEqual(self.postings(), [
    (self.rack, self.rack.lost_found_used, 5, self.a, loss),
    (self.extra.lost_found_used, self.extra, 2, self.b, wrong_lot),
    (self.extra.lost_found_used, self.extra, 3, self.a, wrong_day)])
'''),
    (4, 'company', 'Keep different companies separate when posting a single batch.', '''
self.post(self.a, 4)
first = self.sheet()
loss = self.entry(first, self.a, 4, 2)
partner = create_company('Shared warehouse', self.company.currency)
with set_company(partner):
    second = self.sheet(self.extra, company=partner)
    gain = self.entry(second, self.a, 0, 2)
with self.mode(self.a):
    self.Inventory.confirm([first, second])
self.assertCountEqual(self.postings(), [
    (self.rack, self.rack.lost_found_used, 2, self.a, loss),
    (self.extra.lost_found_used, self.extra, 2, self.a, gain)])
self.assertCountEqual([(m.origin, m.company) for m in self.posted()],
    [(loss, self.company), (gain, partner)])
'''),
]


FAULTS = [
    ('selection', LOTS, 'if lot.active and lot.product.type', 'if lot.product.type'),
    ('ledger', CORE, 'forecast=False, stock_assign=False', 'forecast=False, stock_assign=True'),
    ('reading', LOTS, 'line.quantity = Unit.compute_qty(unit, qty, line.unit)',
        'line.quantity = qty'),
    ('tampered', LOTS, 'line != self.quantity.line or qty is None', 'qty is None'),
    ('late', CORE, 'if line.unit.round(expected - line.expected_quantity):',
        'if line.quantity is not None and line.unit.round(expected - line.expected_quantity):'),
    ('split', CORE, 'losses.sort(key=lambda m: m.from_location.id)',
        'losses.sort(key=lambda m: -m.from_location.id)'),
    ('separation', CORE, 'groups[sheet.company.id, sheet.date, key]',
        'groups[sheet.company.id, key]'),
    ('company', CORE, 'groups[sheet.company.id, sheet.date, key]',
        'groups[sheet.date, key]'),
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
        title='Fabric warehouse cycle counts and bin reconciliation',
        briefs=list(BRIEFS), updates=[dict(note) for note in UPDATES],
        db_modules=['stock_lot_sled'],
        starter={'public/test_annual.py': PUBLIC},
        hidden={'hidden/test_cycle.py': hidden}, facts=facts,
        reference=reference, alternate=alternate,
        mutants=[{path: change(reference[path], old, bad)}
            for _, path, old, bad in FAULTS],
        mutant_tests=[names[name] for name, *_ in FAULTS])
