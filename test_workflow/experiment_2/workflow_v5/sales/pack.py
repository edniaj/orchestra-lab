"""Tryton sales campaign funding, using the original application catalog."""
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROMO, DISCOUNT, AMEND = [
    f'trytond/modules/{module}/sale.py'
    for module in ('sale_promotion', 'sale_discount', 'sale_amendment')]
MODULES = ['sale_amendment', 'sale_discount', 'sale_promotion']

BRIEFS = [
    'Our stores are introducing sponsored deals. Apply the launch agreement '
    'to promotion runs, including a second run after the offers change.',
    'Some orders cost more than the sponsor will pay. Split the available '
    'funds under the settlement rules and accept negotiated discounts.',
    'Partly invoiced orders are now in scope. Preserve existing commitments '
    'and use the revised volume test for new funding.',
    'Customers are amending funded orders at close. Apply the approved '
    'changes and make sure the next invoice honours the revised deal.',
]

RECORDS = [
    ('retail/sponsored-launch.md', """# Store launch · 2 September

The tills run sale.apply_promotion() with transaction context campaign_budget,
a nonnegative decimal string in the sale currency. campaign_exclude is an
optional list of product IDs. A missing or null budget keeps today's normal
behaviour, including catalogue pricing, regardless of the exclusion list.
No new stored data or required add-ons. The pilot covers fully funded orders.

Start each run by restoring every ordinary sale line from draft_unit_price.
Capture the current unit price there if blank. Zero is a price. Clear old
promotions even if all offers vanished. Leave headings, comments, subtotals
and the original base prices alone. These are the live lines in sale order.

Keep normal promotion discovery and amount thresholds. Only positive
quantities of products with a positive restored price and a unit qualify.
Exclude listed products. Keep each campaign's product, category and unit
restrictions. Only eligible lines count towards its quantity threshold.
Use the restored rate as unit_price in each formula, without consulting
the catalogue or stacking offers. Compare nonnegative offers rounded to
product price precision. The lowest strict improvement wins. Break ties
by smaller promotion ID. Record the winner on the line only if it actually
gets a reduction. For instance a 25% offer on two units at 20 charges 15
each even if today's catalogue lists them at 24.
"""),
    ('finance/funding.md', """# Sponsor settlement · 6 September

Use these rules for every funded run, including the pilot stores. The
currency's rounding increment is the funding unit, which may be 0.05.
Discard any incomplete increment of budget. Each winning line requests
the whole increments in its full saving (restored price less winning
price, times ordered quantity). Discard any remainder of that request.

Pay requests in full when possible. Otherwise divide the available whole
increments in proportion to those integer requests. Give each line the
whole part of its share, then award the leftover increments one per line
in descending order of fractional remainder. Ties go to the earlier line
on the sale. Never pool repeated products. Divide each award by quantity
and truncate the per-unit reduction to product price precision before
subtracting it. Do not redistribute dust. Zero budget still resets prices.

Staff can renegotiate a draft by entering a discount rate or amount under
this same budget. Whenever the ordinary edit computes a new unit price,
keep the usual discount display and amount, replace the saved draft price
with that negotiated rate and clear that line's promotion immediately.
Defer the next funding run. Do not change other lines during the edit.
"""),
    ('billing/reservations.md', """# Existing commitments · 10 September

An ordinary line with nonzero net invoiced quantity is locked for the whole
funding run, including the reset. Use the normal invoiced quantity rules
with credits, unit conversions and recreated invoices. Even an over-credit
locks the line. Net zero makes it available again.

Reserve funds first for each locked promotion with positive ordered
quantity and a saved draft price above its current rate. Reserve the
saving on its entire ordered quantity, rounded UP to a whole currency
increment per line. Even exclusions and expired deals retain their
commitment. Never reduce funds below zero. No promotion means no reserve.

Locked lines are ineligible. For the campaign quantity test, convert
each eligible line to the campaign unit without rounding, then sum.
Preserve the usual whole-sale amount tests. Existing invoices and
the rates on locked lines stay intact.
"""),
    ('retail/close.md', """# Amendments at close · 15 September

With a campaign budget, reject a Change Line amendment to a locked line
with AmendmentValidateError before changing anything. Look at the live
order even when the amendment refers to an older copy of its line.

For an unlocked line, apply the proposed details as usual, take the entered
price as its new draft rate and immediately rerun funding on the entire
updated sale. A change of product or quantity can redistribute funding
to its neighbours. Keep base prices and the proposal itself intact.
Other amendment actions and orders without a budget keep existing behaviour.

Invoice the remaining quantity at the resulting sale rate. Do not allocate
the budget again at billing. Retain invoice origins, taxes, moves and
accounts, and issue no line when there is no outstanding balance.
"""),
]

CHECKS = [
    (1, 'offers', 'Compare independent rounded offers on negotiated prices with stable ties.'),
    (1, 'reset', 'Restore saved prices including zero even if no campaign remains.'),
    (1, 'eligibility', 'Only eligible products in qualifying campaigns can receive funding.'),
    (1, 'ordinary', 'No budget preserves the usual catalogue-based promotion.'),
    (2, 'shares', 'Integer requests, fractional ranking and sale order decide each award.'),
    (2, 'increment', 'Respect cash increments, price precision and a zero balance.'),
    (2, 'negotiation', 'Manual discount edits update only their own saved terms.'),
    (3, 'reserve', 'A partly billed deal reserves its entire rounded-up saving.'),
    (3, 'release', 'Offsetting credits and recreated invoices unlock only net-zero rows.'),
    (3, 'volume', 'Only eligible open quantity counts, without intermediate unit rounding.'),
    (4, 'rebalance', 'Reallocate across the updated live sale after a line amendment.'),
    (4, 'refuse', 'Reject a locked amendment before mutating any line.'),
    (4, 'unrelated', 'Leave other actions and ordinary amendments unchanged.'),
    (4, 'invoice', 'Preserve amended funding, partial billing, links and exhaustion.'),
]


def _change(source, before, after):
    if source.count(before) != 1:
        raise ValueError(before)
    return source.replace(before, after)


def _read(name):
    return (HERE / name).read_text(encoding='utf8')


def _solution(sources, alternate=False):
    awards = _read('alternate.txt' if alternate else 'awards.txt')
    funded = _change(_read('funding.txt'), '    # ALLOCATION', awards.rstrip())
    promo = _change(sources[PROMO], '        promotions = Promotion.get_promotions(self)',
        """        budget = Transaction().context.get('campaign_budget')
        if budget is not None:
            return self._fund_campaigns(Promotion, Decimal(budget))
        promotions = Promotion.get_promotions(self)""")
    marker = '    def apply_promotion(self):'
    promo = _change(promo, marker, funded + '\n' + marker)
    promo = _change(promo, '                        self.unit)\n            pattern',
        """                        self.unit, round=Transaction().context.get(
                            'campaign_budget') is None)
            pattern""")
    promo = _change(promo, '        if line.quantity <= 0 or line.unit_price <= 0:',
        """        context = Transaction().context
        if context.get('campaign_budget') is not None:
            if (line.type != 'line' or not line.product or not line.unit
                    or not line.quantity or not line.unit_price
                    or line.product.id in context.get('campaign_exclude', [])
                    or line._get_invoiced_quantity()):
                return False
        if line.quantity <= 0 or line.unit_price <= 0:""")

    discount = _change(sources[DISCOUNT], 'from trytond.pyson import Eval',
        'from trytond.pyson import Eval\nfrom trytond.transaction import Transaction')
    for setter in ('rate', 'amount'):
        marker = f'\n    @classmethod\n    def set_discount_{setter}('
        discount = _change(discount, marker, """
            if (Transaction().context.get('campaign_budget') is not None
                    and 'draft_unit_price' in self._fields):
                self.draft_unit_price = self.unit_price
                self.promotion = None
""" + marker)

    amend = _change(sources[AMEND], '        sale_line.product = self.product',
        """        funded = (Transaction().context.get('campaign_budget') is not None
            and hasattr(sale, 'apply_promotion'))
        if funded and sale_line._get_invoiced_quantity():
            raise AmendmentValidateError("The line is already invoiced.")
        sale_line.product = self.product""")
    amend = _change(amend, '        sale_line.description = self.description',
        """        sale_line.description = self.description
        if funded:
            sale_line.draft_unit_price = self.unit_price
            sale.apply_promotion()""")
    return {PROMO: promo, DISCOUNT: discount, AMEND: amend}


def build(sources):
    reference = _solution(sources)
    faults = [
        (PROMO, 'if line.draft_unit_price is None:  # capture', 'if True:', '1_reset'),
        (PROMO, 'offer, campaign.id, campaign', 'offer, -campaign.id, campaign', '1_offers'),
        (PROMO, 'key=lambda i: (-remainders[i], i)', 'key=lambda i: (-remainders[i], -i)', '2_shares'),
        (PROMO, 'rounding=ROUND_DOWN', 'rounding=None', '2_increment'),
        (DISCOUNT, 'self.draft_unit_price = self.unit_price\n                self.promotion = None\n\n    @classmethod\n    def set_discount_amount',
            'self.promotion = None\n\n    @classmethod\n    def set_discount_amount', '2_negotiation'),
        (PROMO, 'rounding=ROUND_CEILING', 'rounding=ROUND_DOWN', '3_reserve'),
        (PROMO, "self.unit, round=Transaction().context.get(\n                            'campaign_budget') is None",
            'self.unit, round=True', '3_volume'),
        (AMEND, 'sale_line.draft_unit_price = self.unit_price', 'pass', '4_rebalance'),
    ]
    common = _read('fixtures.txt')
    return dict(
        title='Sponsor funding across amended sales orders', briefs=BRIEFS,
        starter={'public/test_campaigns.py': common + _read('public.txt')},
        updates=[{path: note} for path, note in RECORDS],
        hidden={'hidden/test_sponsor.py': common + _read('checks.txt')},
        facts=[dict(test=f'test_{stage}_{name}', stage=stage, until=4,
                    source=RECORDS[stage-1][0], rule=rule)
               for stage, name, rule in CHECKS],
        reference=reference, alternate=_solution(sources, True),
        mutants=[{path: _change(reference[path], before, after)}
                 for path, before, after, _ in faults],
        mutant_tests=['test_' + name for *_, name in faults],
        db_modules=MODULES)
