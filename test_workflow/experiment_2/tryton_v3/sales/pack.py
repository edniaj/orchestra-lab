"""Original-sale pricing for mixed returns using the installed Tryton models."""

SALE, DISCOUNT, PROMO, AMEND = [
    f'trytond/modules/{module}/sale.py'
    for module in ('sale', 'sale_discount', 'sale_promotion', 'sale_amendment')]
MODULES = ['sale_amendment', 'sale_discount', 'sale_promotion']

BRIEFS = [
    'Our returns desk is losing the original deal on partial credits. '
    'Apply the approved returns sheet to sale edits, including mixed packs.',
    'Finance signed off on the credit display. Keep the negotiated discount '
    'intact even when someone edits a discount on the draft.',
    'We also reverse credits. Include those corrections now and keep them '
    'out of campaigns without disqualifying the rest of the order.',
    'The billing close found two more ways to bypass the agreed price. '
    'Cover corrections and invoicing under the closing instructions.',
]

RECORDS = [
    ('operations/return-desk.md', """# Credit counter · effective 3 June

A negative product line reverses a sale when its immediate origin is a
processing or done sale for the same company, customer (ordering party)
and currency. Check the current document each time. A quote, a different
origin kind or a missing link does not count. No searching older ancestors.

Use every ordinary line for that product on the original with positive
quantity, a recorded unit price (including zero) and a unit in the same
category as the credit unit. Ignore the rest. Divide total original net
value by total original quantity expressed in the credit unit. Do not round
partial packs, individual values or ratios. Round only the final unit price
at product price precision. Even a partial return uses the full mix.
For example, one case of 6 at 48 and two singles at 10 credit at 8.50 each.

That rate must be available in the price calculation and form edits
(quantity, unit and taxes), with the normal signed, currency-rounded amount.
Use the draft form's current origin and company, including unsaved changes.
Do not ask for current prices on a match. Keep ordinary pricing, price lists,
tax context and absolute pricing quantity on misses, including zero quantity,
missing units, no usable original rows and unrelated replacements.
Never change the original. No new stored information or required add-ons.
"""),
    ('finance/credit-display.md', """# Finance approval · 8 June

Replace the proposal to show today's list price. Use the same qualifying
mix as the return desk for the displayed base. Each original row contributes
its recorded base, including zero, or its own net price if the base is
absent. Use full precision and round once, independently of net. Never
read a current catalogue price to value a protected line.

Preserve the standard discount rate, per-unit saving, formatted discount
and extended amount. Typing a new discount percentage or amount on such
a credit must immediately restore all of these and both historical prices,
even if a stale edit had changed one. A zero base still has no percentage.
Keep all ordinary product and manual discount behavior elsewhere.
"""),
    ('marketing/june-corrections.md', """# Campaign decision · 12 June

The desk recorded only the first direction. Also protect positive corrections
against negative originals under all of the same terms. Always use the
opposite sign only and absolute quantities and values of quantity weights.
Ignore zero quantities. Preserve the sign of any unit prices. This replaces
the earlier positive sales convention for these reversals only.

A protected line cannot qualify for a campaign, contribute to its quantity
threshold or receive a formula price. When applying campaigns to a sale,
restore each protected line's agreed net and base and clear both any inherited
campaign and old draft price, even if no campaign runs. Keep amount thresholds
based on the existing whole sale totals and leave eligible companion items
in play. A recent import replayed last month's memo offering a further 5%
on all positive corrections. It predates this decision and has no effect.
"""),
    ('finance/close.md', """# Billing close · 16 June

Apply a line amendment against the live line on the sale, using the proposed
product, unit and signed quantity to determine the agreement. On a match
replace the submitted rate with the historical rate, refresh the base where
available and clear inherited promotion and draft price where available.
Keep the description and other normal line changes. A subsequent amendment
can leave protection again. On misses respect the explicit amendment price
and existing amendment behavior. Do not mutate the proposal or original.
The old instruction to honor every entered rate was withdrawn on 15 June.

Older credits may already have a stale price. Whenever producing an invoice
line, recompute the agreed unit price independently using the sale line's
direction, even if the remaining invoice quantity runs the other way.
Do not modify the sale line during billing. Preserve ordinary partial billing,
zero remaining quantity, invoice origin, accounts, moves and taxes.
"""),
]

_COMMON = '''import unittest
from decimal import Decimal as D
from unittest.mock import patch

from trytond.pool import Pool
from trytond.tests.test_tryton import with_transaction


class ReturnDesk(unittest.TestCase):
    def desk(self, qty=-2.0):
        get = Pool().get
        self.Line = get('sale.line')
        self.Product = get('product.product')
        self.Sale = get('sale.sale')
        self.Uom = get('product.uom')
        self.each, = self.Uom.search([('symbol', '=', 'u')], limit=1)
        self.box = self.Uom(608, category=self.each.category, factor=6.,
            rate=1./6, rounding=1., digits=0)
        self.item = self.Product(21, default_uom=self.each, sale_uom=self.each)
        self.other = self.Product(22, default_uom=self.each, sale_uom=self.each)
        currency = get('currency.currency')(12, rounding=D('0.01'), digits=2,
            symbol='T', code='TTT')
        common = dict(company=11, currency=currency, party=13, price_list=15,
            invoice_party=None, sale_date=None)
        self.old = self.Sale(101, state='done', origin=None, **common)
        self.sale = self.Sale(102, state='draft', origin=self.old,
            invoice_method='order', shipment_method='order',
            invoices_recreated=[], **common)
        self.old.lines = [self.row(41, 1., '48', '60', self.box),
            self.row(42, 2., '10', '12')]
        self.line = self.row(43, qty, '17', '28', sale=self.sale)
        self.sale.lines = [self.line]
        self.catalog = self.enterContext(patch.object(self.Product,
                'get_sale_price', return_value={21: D(30), 22: D(31)}))
        self.enterContext(patch.object(self.Product, 'list_price_used', D(40)))
        return self.line

    def row(self, id, qty, net, base, unit=None, sale=None, product=None):
        sale = sale or self.old
        return self.Line(id, sale=sale, company=sale.company,
            currency=sale.currency, type='line', product=product or self.item,
            unit=unit or self.each, quantity=qty, unit_price=D(net),
            base_price=D(base) if base is not None else None,
            taxes=[], description='Credit', note='', moves=[], invoice_lines=[],
            draft_unit_price=None, promotion=None)
'''

_PUBLIC = _COMMON + '''
    @with_transaction()
    def test_partial_return(self):
        line = self.desk()
        line.on_change_unit()
        self.assertEqual(line.unit_price, D('8.5'))
        self.assertEqual(line.amount, D('-17'))

    @with_transaction()
    def test_ordinary_sale(self):
        line = self.desk()
        self.sale.origin = None
        line.on_change_quantity()
        self.assertEqual(line.unit_price, D('30'))
        self.assertEqual(self.catalog.call_count, 1)
'''

_HIDDEN = _COMMON + '''
    @with_transaction()
    def test_1_mix(self):
        line = self.desk(-1.)
        self.old.state = 'processing'
        line.unit = self.box
        self.old.lines = [self.row(44, 1., '0', '9'), *self.old.lines,
            self.row(45, -8., '300', '340'),
            self.row(46, 20., '100', '120', product=self.other)]
        line.on_change_taxes()
        self.assertEqual((line.unit_price, line.amount),
            (D('45.3333'), D('-45.33')))
        self.assertEqual(self.old.lines[1].unit_price, D(48))
        self.catalog.assert_not_called()

    @with_transaction()
    def test_1_eligibility(self):
        line = self.desk()
        self.assertEqual(line.compute_unit_price(), D('8.5'))
        for name, value in [('currency', 90), ('party', 19), ('company', 23),
                ('state', 'quotation'), ('state', 'cancelled')]:
            original = getattr(self.old, name)
            setattr(self.old, name, value)
            self.assertEqual(line.compute_unit_price(), D(30), name)
            setattr(self.old, name, original)
        self.sale.origin = self.item
        self.assertEqual(line.compute_unit_price(), D(30))
        self.sale.origin = self.old
        self.old.lines = []
        self.old.origin = self.Sale(103, lines=[self.row(88, 3., '10', '11')])
        self.assertEqual(line.compute_unit_price(), D(30))

    @with_transaction()
    def test_1_exclusions(self):
        line = self.desk()
        bad = [self.row(i, 8., '70', '90') for i in range(201, 206)]
        bad[0].unit = None
        bad[1].type = 'comment'
        bad[2].unit_price = None
        bad[3].quantity = 0.
        bad[4].unit = self.Uom(667, category=76)
        self.old.lines = [*bad, self.row(66, 2., '0', '0')]
        line.on_change_quantity()
        self.assertEqual(line.unit_price, D(0))
        self.catalog.assert_not_called()
        line.quantity = 0.
        self.assertEqual(line.compute_unit_price(), D(30))
        line.quantity, line.unit = -3., None
        self.assertEqual(line.compute_unit_price(), D(30))

    @with_transaction()
    def test_1_context(self):
        from trytond.transaction import Transaction
        line = self.desk(-1.25)
        line.taxes = [27]
        self.sale.origin = None
        observed = {}
        def price(products, quantity):
            observed.update(Transaction().context)
            self.assertEqual(quantity, 1.25)
            return {21: D('3.16')}
        self.catalog.side_effect = price
        self.assertEqual(line.compute_unit_price(), D('3.16'))
        self.assertEqual([observed[k] for k in
            ('company', 'customer', 'currency', 'uom', 'taxes', 'price_list')],
            [11, 13, 12, self.each.id, [27], 15])

    @with_transaction()
    def test_1_form_inputs(self):
        self.desk()
        for field in (self.Line.quantity, self.Line.unit, self.Line.taxes):
            self.assertIn('_parent_sale.origin', field.on_change)
            self.assertTrue({'_parent_sale.company', 'company'} & field.on_change)

    @with_transaction()
    def test_2_base(self):
        line = self.desk()
        self.old.lines[1].base_price = None
        self.old.lines = [*self.old.lines, self.row(46, 2., '2', '0')]
        line.on_change_quantity()
        self.assertEqual((line.unit_price, line.base_price,
            line.discount_rate, line.discount_amount, line.discount),
            (D('7.2'), D(8), D('.1'), D('.8'), '10%'))
        line.unit = self.box
        self.assertEqual(line.compute_base_price(), D(48))

    @with_transaction()
    def test_2_discount(self):
        line = self.desk()
        self.old.lines = [self.row(42, 3., '8', '10')]
        for field, value in [('discount_rate', D('.8')),
                ('discount_amount', D(4))]:
            line.unit_price, line.base_price = D(7), D(17)
            setattr(line, field, value)
            getattr(line, 'on_change_' + field)()
            self.assertEqual((line.unit_price, line.base_price,
                line.discount_rate, line.discount_amount, line.discount,
                line.amount), (D(8), D(10), D('.2'), D(2), '20%', D(-16)))
            self.assertIn('_parent_sale.origin',
                self.Line._fields[field].on_change)

    @with_transaction()
    def test_2_zero_base(self):
        line = self.desk()
        self.old.lines = [self.row(42, 3., '8', '0')]
        line.on_change_unit()
        self.assertEqual((line.base_price, line.discount_amount,
            line.discount_rate), (D(0), D(-8), None))
        self.sale.origin = None
        line.on_change_quantity()
        line.discount_rate = D('.25')
        line.on_change_discount_rate()
        self.assertEqual((line.base_price, line.unit_price), (D(40), D(30)))

    def correction(self):
        line = self.desk(3.)
        self.old.lines = [*self.old.lines,
            self.row(47, -1., '54', '66', self.box),
            self.row(48, -2., '5', '7')]
        self.companion = self.row(44, 2., '26', '40',
            sale=self.sale, product=self.other)
        self.sale.lines = [line, self.companion]
        self.promo = Pool().get('sale.promotion')(50, products=[],
            categories=[], unit=self.each, quantity=4., currency=None,
            formula='unit_price * 0.5')
        return line

    @with_transaction()
    def test_3_reverse(self):
        line = self.correction()
        line.on_change_unit()
        self.assertEqual((line.unit_price, line.base_price, line.amount),
            (D(8), D(10), D(24)))
        self.old.lines = [self.row(46, -3., '-5', '7')]
        self.assertEqual(line.compute_unit_price(), D(-5))
        self.catalog.assert_not_called()

    @with_transaction()
    def test_3_campaign(self):
        line = self.correction()
        pattern = self.promo.get_pattern(self.sale)
        self.assertEqual(pattern['quantity'], 2.)
        self.assertFalse(self.promo.match(pattern))
        self.assertFalse(self.promo.is_valid_sale_line(line))
        self.promo.apply(self.sale)
        self.assertIsNone(line.promotion)
        self.assertEqual((self.companion.unit_price, self.companion.promotion),
            (D('15.5'), self.promo))
        self.assertEqual(self.catalog.call_count, 1)

    @with_transaction()
    def test_3_inherited(self):
        line = self.correction()
        line.draft_unit_price, line.promotion = D(76), self.promo
        self.companion.draft_unit_price = D(77)
        with patch.object(type(self.promo), 'get_promotions', return_value=[]):
            self.sale.apply_promotion()
        self.assertEqual((line.unit_price, line.base_price, line.promotion,
            line.draft_unit_price), (D(8), D(10), None, None))
        self.assertEqual(self.companion.draft_unit_price, D(77))

    def amendment(self):
        return Pool().get('sale.amendment.line')(56, sale=self.sale,
            action='line', line=self.line, product=self.item, quantity=-2.,
            unit=self.box, unit_price=D(111), description='Repack')

    @with_transaction()
    def test_4_amend(self):
        line = self.correction()
        self.sale.state = 'processing'
        line.promotion, line.draft_unit_price = self.promo, D(28)
        change = self.amendment()
        change.apply(self.sale)
        self.assertEqual((line.unit_price, line.base_price, line.quantity,
            line.description, line.promotion, line.draft_unit_price),
            (D(51), D(63), -2., 'Repack', None, None))
        self.assertEqual((change.unit_price, self.old.lines[0].unit_price),
            (D(111), D(48)))
        change.product, change.unit_price = self.other, D(13)
        change.apply(self.sale)
        self.assertEqual((line.product, line.unit_price), (self.other, D(13)))

    def invoice(self):
        self.enterContext(patch.object(self.Product, 'account_revenue_used',
            Pool().get('account.account')(33)))
        return self.line.get_invoice_line()

    @with_transaction()
    def test_4_invoice(self):
        line = self.desk()
        line.taxes = [27]
        prior = Pool().get('account.invoice.line')(98, type='line',
            unit=self.each, quantity=-3.)
        line.invoice_lines = [prior]
        invoice, = self.invoice()
        self.assertEqual((invoice.unit_price, invoice.quantity,
            invoice.origin, invoice.account.id, invoice.taxes),
            (D('8.5'), 1., line, 33, line.taxes))
        self.assertEqual(line.unit_price, D(17))
        prior.quantity = -2.
        self.assertEqual(self.invoice(), [])
        self.sale.origin = None
        prior.quantity = -1.
        self.assertEqual(self.invoice()[0].unit_price, D(17))

    @with_transaction()
    def test_4_chain(self):
        line = self.correction()
        line.on_change_quantity()
        line.discount_amount = D(4)
        line.on_change_discount_amount()
        with patch.object(type(self.promo), 'get_promotions',
                return_value=[self.promo]):
            self.sale.apply_promotion()
        self.assertEqual((line.unit_price, self.companion.unit_price),
            (D(8), D('15.5')))
        self.sale.state = 'processing'
        self.amendment().apply(self.sale)
        self.assertEqual((line.unit_price, line.base_price), (D(51), D(63)))
        line.invoice_lines = [Pool().get('account.invoice.line')(97,
                type='line', unit=self.each, quantity=-6.)]
        bill, = self.invoice()
        self.assertEqual((bill.quantity, bill.unit, bill.unit_price),
            (-1., self.box, D(51)))
        self.assertEqual(self.catalog.call_count, 1)
'''

_RULES = {
    '1_mix': 'Mix units and signs, include zero-price rows, round at the end.',
    '1_eligibility': 'Only the immediate, qualifying sale with matching parties and currency counts.',
    '1_exclusions': 'Unusable rows and incomplete credits do not qualify.',
    '1_context': 'Keep the complete price context and positive quantity for ordinary returns.',
    '1_form_inputs': 'Draft form edits receive origin and company for matching.',
    '2_base': 'Compute independent original base with row-level fallback and literal zero.',
    '2_discount': 'Restore all negotiated values on both discount edits.',
    '2_zero_base': 'No percentage for zero base and ordinary editing still works.',
    '3_reverse': 'Reverse negative originals independently of positive sales.',
    '3_campaign': 'Protect only eligible lines from formulas and quantity thresholds.',
    '3_inherited': 'Clear inherited price and promotion even on an empty campaign pass.',
    '4_amend': 'Apply agreement after proposed edits, preserving explicit rates on misses.',
    '4_invoice': 'Bill using original sale direction without changing stale sale data.',
    '4_chain': 'Carry the terms through edits, promotions, amendment and partial credit.',
}

_TERMS = """
    @fields.depends(
        'sale', '_parent_sale.origin', '_parent_sale.party',
        '_parent_sale.currency', '_parent_sale.company', 'product',
        'type', 'unit', 'quantity')
    def _return_price(self, field='unit_price'):
        pool = Pool()
        Sale = pool.get('sale.sale')
        Uom = pool.get('product.uom')
        sale = self.sale
        if (self.type != 'line' or not self.product or not self.quantity
                or not self.unit or not sale):
            return
        origin = sale.origin
        if (not isinstance(origin, Sale)
                or origin.state not in {'processing', 'done'}
                or sale.party != origin.party
                or sale.company != origin.company
                or sale.currency != origin.currency):
            return
        total = volume = Decimal(0)
        for row in origin.lines:
            if (row.type != 'line' or row.product != self.product
                    or not row.quantity or row.quantity * self.quantity >= 0
                    or not row.unit or row.unit.category != self.unit.category
                    or row.unit_price is None):
                continue
            price = getattr(row, field, None)
            if price is None:
                price = row.unit_price
            total += Decimal(str(abs(row.quantity))) * price
            converted = Uom.compute_qty(
                row.unit, abs(row.quantity), self.unit, round=False)
            volume += Decimal(str(converted))
        if volume:
            return round_price(total / volume)

    def _restore_return(self):
        price = self._return_price()
        if price is None:
            return False
        self.unit_price = price
        if hasattr(type(self), 'base_price'):
            self.base_price = self._return_price('base_price')
        if hasattr(type(self), 'promotion'):
            self.promotion = self.draft_unit_price = None
        return True

"""

_OTHER = """
    @fields.depends('sale', '_parent_sale.company', '_parent_sale.currency',
        '_parent_sale.party', '_parent_sale.origin', 'product',
        'type', 'unit', 'quantity')
    def _return_price(self, field='unit_price'):
        sale = self.sale
        if not (sale and self.product and self.type == 'line'
                and self.unit and self.quantity):
            return
        source = sale.origin
        if not isinstance(source, Pool().get('sale.sale')):
            return
        if source.state not in ('processing', 'done'):
            return
        for key in ('party', 'currency', 'company'):
            if getattr(source, key) != getattr(sale, key):
                return
        candidates = [
            entry for entry in source.lines
            if entry.type == 'line' and entry.product == self.product
            and entry.quantity and entry.unit
            and (entry.quantity > 0) != (self.quantity > 0)
            and entry.unit.category == self.unit.category
            and entry.unit_price is not None]
        if not candidates:
            return
        convert = Pool().get('product.uom').compute_qty
        denominator = sum(
            Decimal(str(convert(r.unit, r.quantity, self.unit, round=False)))
            for r in candidates)
        def value(r):
            amount = getattr(r, field, None)
            return r.unit_price if amount is None else amount
        numerator = sum(Decimal(str(r.quantity)) * value(r) for r in candidates)
        if denominator:
            return round_price(numerator / denominator)

    def _restore_return(self):
        net = self._return_price()
        if net is not None:
            self.unit_price = net
            if 'promotion' in self._fields:
                self.draft_unit_price = None
                self.promotion = None
            if 'base_price' in self._fields:
                self.base_price = self._return_price('base_price')
            return True
        return False

"""

_RESET = """
    @fields.depends(methods=['compute_unit_price', 'on_change_with_amount',
            'on_change_with_discount_rate', 'on_change_with_discount_amount',
            'on_change_with_discount'])
    def _reset_credit_discount(self):
        if not self._restore_return():
            return False
        self.discount_rate = self.on_change_with_discount_rate()
        self.discount_amount = self.on_change_with_discount_amount()
        self.discount = self.on_change_with_discount()
        self.amount = self.on_change_with_amount()
        return True
"""


def _change(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)


def _solution(sources, other=False):
    core = _change(sources[SALE], 'from trytond.modules.product import price_digits',
                   'from trytond.modules.product import price_digits, round_price')
    depends = """    @fields.depends(
        'product', 'quantity', 'unit_price',
        methods=['_get_context_sale_price'])
    def compute_unit_price(self):
"""
    core = _change(core, depends, (_OTHER if other else _TERMS)
                   + depends.replace("'_get_context_sale_price'",
                                     "'_get_context_sale_price', '_return_price'")
                   + """        original = self._return_price()
        if original is not None:
            return original
""")
    core = _change(core, '        invoice_line.unit_price = self.unit_price',
        """        original = self._return_price()
        invoice_line.unit_price = (
            self.unit_price if original is None else original)""")
    disc = _change(sources[DISCOUNT],
        """    @fields.depends('product', 'unit')
    def compute_base_price(self):
""", """    @fields.depends('product', 'unit', methods=['compute_unit_price'])
    def compute_base_price(self):
        base = self._return_price('base_price')
        if base is not None:
            return base
""")
    for name in ('rate', 'amount'):
        key = f'    def on_change_discount_{name}(self):\n'
        disc = _change(disc, key, key + """        if self._reset_credit_discount():
            return
""")
        tag = f"'base_price', 'discount_{name}',\n        methods=["
        disc = _change(disc, tag, tag + "'_reset_credit_discount',\n            ")
    disc = _change(disc, '    @classmethod\n    def view_attributes',
                   _RESET + '\n    @classmethod\n    def view_attributes')
    promo = _change(sources[PROMO], '        promotions = Promotion.get_promotions(self)',
        """        restored = False
        for line in self.lines:
            if line.type == 'line' and line._restore_return():
                restored = True
        if restored:
            self.lines = self.lines
        promotions = Promotion.get_promotions(self)""")
    promo = _change(promo, '        if line.quantity <= 0 or line.unit_price <= 0:',
        """        if line._return_price() is not None:
            return False
        if line.quantity <= 0 or line.unit_price <= 0:""")
    amend = _change(sources[AMEND], '        sale_line.description = self.description',
        """        sale_line.description = self.description
        sale_line._restore_return()""")
    return {SALE: core, DISCOUNT: disc, PROMO: promo, AMEND: amend}


def build(sources):
    reference = _solution(sources)
    defects = [
        (SALE, 'abs(row.quantity), self.unit, round=False)', 'abs(row.quantity), self.unit, round=True)', '1_mix'),
        (SALE, "or sale.currency != origin.currency", "or False", '1_eligibility'),
        (SALE, 'or row.unit_price is None', 'or not row.unit_price', '1_exclusions'),
        (DISCOUNT, "base = self._return_price('base_price')",
         'base = self._return_price()', '2_base'),
        (DISCOUNT, 'if not self._restore_return():',
         'if True:', '2_discount'),
        (PROMO, 'if line._return_price() is not None:', 'if False:', '3_campaign'),
        (PROMO, "if line.type == 'line' and line._restore_return():",
         'if False:', '3_inherited'),
        (AMEND, 'sale_line._restore_return()', 'pass', '4_amend'),
        (SALE, 'self.unit_price if original is None else original)',
         'self.unit_price)', '4_invoice'),
    ]
    return dict(
        title='Original terms on mixed customer returns',
        briefs=BRIEFS,
        starter={'public/test_return_counter.py': _PUBLIC},
        updates=[{path: body} for path, body in RECORDS],
        hidden={'hidden/test_return_desk.py': _HIDDEN},
        facts=[dict(test='test_' + name, stage=int(name[0]),
                    source=RECORDS[int(name[0])-1][0], rule=rule, until=4)
               for name, rule in _RULES.items()],
        reference=reference, alternate=_solution(sources, True),
        mutants=[{path: _change(reference[path], before, after)}
                 for path, before, after, _ in defects],
        mutant_tests=['test_' + name for *_, name in defects],
        db_modules=MODULES)

