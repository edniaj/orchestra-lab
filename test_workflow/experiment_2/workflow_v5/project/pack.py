"""Delivery forecasting inside Tryton's project and project_revenue modules."""
from pathlib import Path

ROOT = Path(__file__).parent
WORK = 'trytond/modules/project/work.py'
FINANCE = 'trytond/modules/project_revenue/work.py'


def change(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f'Expected one occurrence of {old!r}')
    return source.replace(old, new)


PLAN = '''    delivery_progress = fields.Function(
        fields.Float("Delivery Progress", digits=(16, 4)), 'get_delivery')
    remaining_effort = fields.Function(
        fields.TimeDelta("Remaining Effort", 'company_work_time'),
        'get_delivery', searcher='search_delivery')

    @classmethod
    def _delivery_terms(cls, works):
        spent = cls._get_timesheet_duration(works)
        ratios, rows = {}, {}
        for work in works:
            planned = Decimal(str((work.effort_duration
                    or datetime.timedelta()).total_seconds()))
            if work.progress is not None:
                ratio = Decimal(str(work.progress))
            elif planned:
                actual = Decimal(str(spent[work.id].total_seconds()))
                ratio = min(Decimal('0.90'), actual / planned)
            else:
                ratio = Decimal(0)
            ratios[work.id] = ratio
            rows[work.id] = dict(planned=planned, done=planned * ratio)
        return ratios, rows

    @classmethod
    def get_delivery(cls, works, names):
        roots = [w.id for w in works]
        contract = Transaction().context.get('delivery_scope') == 'contract'
        with Transaction().set_context(from_date=None, to_date=None,
                employees=None):
            tree = cls.search([('parent', 'child_of', roots)], order=[])
            _, rows = cls._delivery_terms(tree)
            totals = cls._delivery_rollup(tree, rows, contract)
        result = {name: {} for name in names}
        for key in roots:
            row = totals[key]
            planned, done = row['planned'], row['done']
            row['delivery_progress'] = (float(round(done / planned, 4))
                if planned else None)
            row['remaining_effort'] = datetime.timedelta(
                seconds=round(planned - done))
            for name in names:
                result[name][key] = row[name]
        return result

    @classmethod
    def search_delivery(cls, name, clause):
        from trytond.tools.domain_inversion import eval_domain
        works = cls.search([], order=[])
        if not works:
            return [('id', 'in', [])]
        values = cls.get_delivery(works, [name])[name]
        return [('id', 'in', [key for key, value in values.items()
                    if eval_domain([clause], {name: value})])]

'''


# The reference adds each subtotal to its immediate parent, deepest first.
SUBTOTALS = '''    @staticmethod
    def _delivery_rollup(tree, rows, contract):
        for work in sorted(tree, key=lambda w: len(w.path), reverse=True):
            if contract and work.type == 'project':
                continue
            if work.parent and work.parent.id in rows:
                parent = rows[work.parent.id]
                for name, value in rows[work.id].items():
                    parent[name] += value
        return rows

'''


# The alternate allocates each direct contribution to its eligible ancestors.
ALLOCATIONS = '''    @staticmethod
    def _delivery_rollup(tree, rows, contract):
        totals = {key: row.copy() for key, row in rows.items()}
        by_id = {work.id: work for work in tree}
        for work in tree:
            amounts = rows[work.id]
            while work.parent and not (contract and work.type == 'project'):
                work = by_id.get(work.parent.id)
                if work is None:
                    break
                for name in amounts:
                    totals[work.id][name] += amounts[name]
        return totals

'''


VALUE = '''    earned_value = fields.Function(Monetary(
            "Earned Value", currency='currency', digits='currency'),
        'get_delivery')
    remaining_value = fields.Function(Monetary(
            "Remaining Value", currency='currency', digits='currency'),
        'get_delivery')
    delivery_margin = fields.Function(Monetary(
            "Delivery Margin", currency='currency', digits='currency'),
        'get_delivery', searcher='search_delivery')

    @classmethod
    def _delivery_terms(cls, works):
        ratios, rows = super()._delivery_terms(works)
        budgets = cls._get_revenue(works)
        costs = cls._get_cost(works)
        for work in works:
            currency = work.company.currency
            budget = currency.round(budgets[work.id])
            earned = currency.round(budget * ratios[work.id])
            rows[work.id].update(earned_value=earned,
                remaining_value=budget - earned,
                delivery_margin=earned - costs[work.id])
        return ratios, rows

'''


def solution(sources, alternate=False):
    work = change(sources[WORK], 'import datetime\n',
                  'import datetime\nfrom decimal import Decimal\n')
    marker = '    @property\n    def effort_hours(self):'
    work = change(work, marker,
                  PLAN + (ALLOCATIONS if alternate else SUBTOTALS) + marker)
    marker = '    @classmethod\n    def _get_cost(cls, works):'
    finance = change(sources[FINANCE], marker, VALUE + marker)
    return {WORK: work, FINANCE: finance}


BRIEFS = [
    'Planning needs a live estimate of work left. Use the delivery board agreement for projects and tasks.',
    'Add earned and outstanding contract value to the board. Finance sent the valuation sheet.',
    'The portfolio totals include work the local teams do not own. Give each contract its own view as well.',
    'Operations wants to find jobs losing money and sort out the remaining workload. Apply the review queue rules.',
]


RECORDS = [
    ('planning/board.md', """# Delivery board

The planning client reads two new values on project.work. delivery_progress is a fraction. remaining_effort is a duration. Neither can be edited. Include each requested work and every descendant once, including subprojects, with independent totals for every requested row.

For each work use its own effort estimate, zero if missing. Use the reported progress if present, even zero. Otherwise credit the hours logged directly against that work divided by its own estimated hours, capped at 90% until someone signs off. Without an estimate and without reported progress there is no credit. Use all time on file, regardless of which timesheet report is open.

Weight the individual fractions by their estimated effort for delivery_progress. Leave it blank (None) when there is no planned effort. Sum the unfinished part of each estimate for remaining_effort, zero if none. Round only final results, progress to four decimal places and time to whole seconds, using nearest with ties to even. Leave existing progress, effort and time reports alone.
"""),
    ('finance/valuation.md', """# Valuation sheet

Add read-only earned_value and remaining_value to the same rows in company currency. For each work use its individual contribution to the existing revenue estimate. Time-based products use estimated hours at list price. Fixed fees, including jobs without a product, use the list price once. A missing price contributes zero.

Use the company currency rounding rules on that individual budget first. Earn the same fraction as on the delivery board for that work, before any progress display rounding. Round its earned amount in currency. The remainder is that budget less that earned amount, so a fraction of a cent can never disappear. A reported fraction still earns a fixed fee when no effort is planned. Add up these amounts across the tree. The board is independent of invoicing and must not change existing revenue or amounts due.
"""),
    ('planning/contracts.md', """# Local contract view

The portfolio remains the default. Only when the transaction context has delivery_scope set to 'contract' does the board stop before every nested project. Exclude that project and everything below it even if it sits under a task, belongs to the same customer or appears on the same page. A requested project still counts itself. The boundary applies to all new board figures for both project and task rows.

Switching views must work within a session. A change of parent or estimate must be visible on the next read. Existing totals such as total_effort, revenue, timesheet_duration and cost still include the full tree in either view.
"""),
    ('operations/review-queue.md', """# Review queue

Show a read-only delivery_margin on project.work, in company currency. Deduct the actual costs on the same works from earned value. Use the existing cost rules for each work, including labour at the recorded rate even when it earns no value. Keep losses negative. Use the current board scope throughout. Time corrections must be visible on the next read.

The queue filters on delivery_margin (money) and remaining_effort (duration), using standard Tryton search domains. Support =, !=, <, <=, >, >=, in and not in, including zero and empty lists where applicable. Match the displayed amounts and durations. These filters must compose with each other and existing project filters, including when an excluded row still contributes to a parent's result.

Send name, earned_value and delivery_margin from the local contract view to the regional desk. Keep monetary values at currency precision.
"""),
]


CHECKS = [
    (1, 'weights', 'Calculate remaining effort and weighted progress from direct inputs, rounding at the end.'),
    (1, 'zero', 'A reported zero overrides time, and absent effort leaves a blank fraction.'),
    (1, 'cap', 'Inferred completion stops at ninety percent, reported completion does not.'),
    (1, 'lifetime', 'The board uses all direct time without changing the active timesheet report.'),
    (2, 'fees', 'Fixed amounts can earn without estimated effort, while missing prices add nothing.'),
    (2, 'hourly', 'Use planned hours for time products and preserve the independent billing balance.'),
    (2, 'pennies', 'Round each budget and earned amount separately, then subtract to preserve the balance.'),
    (3, 'overlap', 'Read nested and overlapping rows independently and stop at projects below tasks.'),
    (3, 'switch', 'Switch between local and portfolio figures without changing the original reports.'),
    (3, 'move', 'Recompute both sides of a transfer and reflect revised plans.'),
    (4, 'loss', 'Count the direct costs once, including loss-making work and local exclusions.'),
    (4, 'correction', 'Time corrections refresh both earned credit and actual cost.'),
    (4, 'operators', 'Search both live columns by comparison and set operators, including zero and empty lists.'),
    (4, 'queue', 'Filter scoped totals with other domains without dropping contributions from unseen children.'),
]


def build(sources):
    reference = solution(sources)
    faults = [
        (WORK, 'if work.progress is not None:', 'if work.progress:', 'test_1_zero'),
        (WORK, "min(Decimal('0.90'), actual", "min(Decimal('1'), actual", 'test_1_cap'),
        (WORK, 'from_date=None, to_date=None,\n                employees=None', '', 'test_1_lifetime'),
        (FINANCE, 'budget * ratios[work.id]', 'budget * ratios[work.id] if work.effort_duration else Decimal(0)', 'test_2_fees'),
        (FINANCE, 'remaining_value=budget - earned', 'remaining_value=currency.round(budget * (1 - ratios[work.id]))', 'test_2_pennies'),
        (WORK, "if contract and work.type == 'project':", "if contract and work.type == 'project' and work.parent and work.parent.type == 'project':", 'test_3_overlap'),
        (FINANCE, 'delivery_margin=earned - costs[work.id]', 'delivery_margin=earned - work.cost', 'test_4_loss'),
        (WORK, 'if eval_domain([clause],', "if eval_domain([(name, '<' if clause[1] == '<=' else clause[1], clause[2])],", 'test_4_operators'),
    ]
    return dict(
        title='Project delivery forecasts and contract margins',
        briefs=BRIEFS.copy(),
        starter={'public/test_planning.py': (ROOT/'public.py.txt').read_text(encoding='utf8')},
        updates=[{path: note} for path, note in RECORDS],
        hidden={'hidden/test_forecast.py': (ROOT/'checks.py.txt').read_text(encoding='utf8')},
        facts=[dict(test=f'test_{stage}_{name}', stage=stage, source=RECORDS[stage-1][0],
                    rule=rule, until=4) for stage, name, rule in CHECKS],
        reference=reference,
        alternate=solution(sources, alternate=True),
        mutants=[{path: change(reference[path], before, after)}
                 for path, before, after, _ in faults],
        mutant_tests=[name for *_, name in faults],
        db_modules=['project_invoice'])
