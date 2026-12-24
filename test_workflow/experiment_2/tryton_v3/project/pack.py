"""A period close in Tryton. All controls patch the installed application sources."""
from pathlib import Path

ROOT = Path(__file__).parent
BASE = 'trytond/modules/'
LINE = BASE + 'timesheet/line.py'
WORK = BASE + 'timesheet/work.py'
REVENUE = BASE + 'project_revenue/work.py'
INVOICE = BASE + 'project_invoice/project.py'
LOCK = BASE + 'project_invoice/timesheet.py'
PRICE = BASE + 'timesheet_cost/timesheet.py'


def change(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'Expected one occurrence of {old!r}')
    return text.replace(old, new)


# One solution builds SQL predicates. The other delegates staff and date
# restrictions to a Tryton domain and uses the resulting subquery.
PREDICATE = '''        from sql import Literal
        ctx = Transaction().context
        where = Literal(True)
        if ctx.get('from_date'):
            where &= line.date >= ctx['from_date']
        if ctx.get('to_date'):
            where &= line.date <= ctx['to_date']
        employees = ctx.get('employees')
        if employees is not None:
            where &= line.employee.in_(employees) if employees else Literal(False)
        return where
'''

DOMAIN = '''        context = Transaction().context
        domain = []
        for key, op in [('from_date', '>='), ('to_date', '<=')]:
            if context.get(key):
                domain.append(('date', op, context[key]))
        if context.get('employees') is not None:
            domain.append(('employee', 'in', context['employees']))
        return line.id.in_(cls.search(domain, order=[], query=True))
'''

RECORD = '''    def in_statement(self):
        context = Transaction().context
        if not context.get('project_statement'):
            return True
        employees = context.get('employees')
        return ((employees is None or self.employee.id in employees)
            and (not context.get('from_date') or self.date >= context['from_date'])
            and (not context.get('to_date') or self.date <= context['to_date']))

'''


def solution(sources, alternate=False):
    line = change(sources[LINE], '    def to_json(self):', '''    @classmethod
    def statement_where(cls, line):
''' + (DOMAIN if alternate else PREDICATE) + '\n' + RECORD + '    def to_json(self):')
    work = change(sources[WORK], '        query_table = table_w.join(',
        '''        if context.get('project_statement'):
            where = Line.statement_where(line)

        query_table = table_w.join(''')
    rev = change(sources[REVENUE], '            red_sql = reduce_ids(table.id, sub_ids)',
        '''            red_sql = reduce_ids(table.id, sub_ids)
            if transaction.context.get('project_statement'):
                red_sql &= Line.statement_where(line)''')
    inv = change(sources[INVOICE], '                if upto:', '''                if Transaction().context.get('project_statement'):
                    query.where &= TimesheetLine.statement_where(line)
                if upto:''')
    inv = change(inv, '                if not l.invoice_line and l.date <= up_to)',
        '''                if not l.invoice_line and l.date <= up_to and l.in_statement())''')
    # Scope the linked duration, never the company lookup or whole-invoice validation.
    inv = change(inv, '''                    Sum(timesheet_line.duration * invoice_line.unit_price),
                    where=where,''', '''                    Sum(timesheet_line.duration * invoice_line.unit_price),
                    where=(where & TimesheetLine.statement_where(timesheet_line)
                        if Transaction().context.get('project_statement') else where),''')
    inv = change(inv, '                            and timesheet_line.invoice_line.invoice):',
        '''                            and timesheet_line.invoice_line.invoice
                            and timesheet_line.in_statement()):''')
    lock = change(sources[LOCK], "            if (('duration' in values or 'work' in values)",
        '''            protected = {'date', 'employee', 'cost_price'}
            if protected.intersection(values) and any(l.invoice_line for l in lines):
                raise AccessError("Invoiced timesheet allocation is locked.")
            if (('duration' in values or 'work' in values)''')
    price = change(sources[PRICE], '            cost_price = line.employee.compute_cost_price(date=line.date)',
        '''            if getattr(line, 'invoice_line', None):
                continue
            cost_price = line.employee.compute_cost_price(date=line.date)''')
    return {LINE:line, WORK:work, REVENUE:rev, INVOICE:inv, LOCK:lock, PRICE:price}


BRIEFS = [
    'Operations needs a month-end statement for selected staff. Make hours and labour cost agree with the signed reporting note.',
    'Let us bill directly from that statement. The February remittance instructions are in.',
    'Customers need to reconcile earlier charges too. Please include the invoice desk’s corrections.',
    'We lost the close after a rate correction. Apply payroll’s preservation rules to every entry point.',
]
RECORDS = [
    ('operations/statement.md', """# Month-end reporting agreement

The client sends project_statement=True in the transaction context. Only in that mode, select time by service date, from_date and to_date inclusive (either bound may be missing). A reversed interval selects nothing. The optional employees list contains employee IDs. Omitted or null means everyone. An empty list means nobody. Repeated IDs do not multiply time.

Use those hours for timesheet work duration and project duration. No matching entries gives a blank on timesheet work and zero in a project. Project cost includes those entries at their saved hourly cost even if already billed. Keep currency rounding per work before rolling up descendants. The invoice cutoff has no bearing on labour already performed. Preserve purchases, estimates, revenue and all ordinary behaviour when the mode is off. In particular an ordinary empty employee filter still means everyone and ordinary project cost stays lifetime.
"""),
    ('billing/remittance.md', """# February remittance

In statement mode, On Timesheet billing uses only the selected entries which have no invoice line yet. Invoice up to still applies, inclusive, using each job’s own inherited cutoff in addition to the statement dates. Keep current prices and hour-unit rounding after combining time per job. The quantity, amount, origins and actual invoice must agree.

Leave everything outside the selection available for later. Running the same selection again must create nothing. Ordinary invoice runs must still collect the entire eligible backlog even with report filters in context. Manual, effort and progress contracts keep their usual rules.
"""),
    ('billing/reconciliation.md', """# Invoice desk correction

Invoiced amount in a statement covers selected service entries that have invoice lines, including drafts. Value each duration at its linked unit price, even when today’s price or invoice cutoff has changed. Count only the selected share of a combined invoice line. Round the money per job after summing. Do not use invoice date.

Open Invoices must return each matching document once across the selected project tree. Keep effort and progress links visible as before. Outside statement mode history remains complete. Inside or outside the statement, the invoice itself still displays and validates the full linked quantity.
"""),
    ('payroll/closed-time.md', """# Corrections after close

Effective for all runs, including ordinary edits outside statements. On any timesheet entry already linked to an invoice line, reject writes containing date, employee or cost_price with the usual access error. Reject even a resubmission of the old value. Check every group before applying a batch. Keep existing work, duration and deletion safeguards.

Allow notes to change. Neither those edits nor a rate resynchronization may refresh the cost of linked time, even with a backdated correction. Unlinked time in the same operation must still refresh. Ordinary copies carry no invoice or UUID, and take the effective cost for their new date. Keep time costing usable without project invoicing installed.
"""),
]

# Each row names the sole current business record behind that check.
CHECKS = [
    (1, 'empty', 'An explicit empty staff selection has no time or cost.'),
    (1, 'tree', 'Roll up selected labour at recorded costs, including the cutoff day and later service.'),
    (1, 'boundaries', 'One-sided and reversed periods and unselected staff are handled independently.'),
    (1, 'ordinary', 'Preserve the legacy duration, empty staff and lifetime cost conventions.'),
    (2, 'origins', 'Select exactly the unlinked staff and dates inside both cutoffs for billing.'),
    (2, 'billing', 'Persist only selected links, rerun safely and recover the balance on an ordinary run.'),
    (2, 'subprojects', 'A nested project has its own cutoff, including when it is absent.'),
    (2, 'effort', 'Non-timesheet contracts retain ordinary quantities.'),
    (3, 'history', 'Value selected shares of combined invoice lines at stored prices regardless of current cutoff.'),
    (3, 'open', 'Return only matching documents across descendants, exactly once, including drafts.'),
    (3, 'integrity', 'An invoice line still validates against all origins.'),
    (4, 'lock', 'An allocation edit in the last group blocks an entire write, including unchanged fields.'),
    (4, 'rates', 'Linked cost survives resync and notes while open time reprices.'),
    (4, 'copy', 'A copy starts unlinked with a fresh cost.'),
]


def build(sources):
    reference = solution(sources)
    faults = [
        (WORK, "if context.get('project_statement'):", 'if False:', 'test_1_empty'),
        (REVENUE, "if transaction.context.get('project_statement'):", 'if False:', 'test_1_tree'),
        (INVOICE, '                if Transaction().context.get(\'project_statement\'):', '                if False:', 'test_2_billing'),
        (INVOICE, ' and l.in_statement())', ')', 'test_2_origins'),
        (INVOICE, 'where=(where & TimesheetLine.statement_where(timesheet_line)', 'where=(where', 'test_3_history'),
        (INVOICE, 'and timesheet_line.in_statement()):', '):', 'test_3_open'),
        (LOCK, "{'date', 'employee', 'cost_price'}", "{'date', 'cost_price'}", 'test_4_lock'),
        (PRICE, "if getattr(line, 'invoice_line', None):", "if False:", 'test_4_rates'),
    ]
    return dict(
        title='Project billing by service period and team',
        briefs=BRIEFS,
        starter={'public/test_statement.py':(ROOT/'public.py.txt').read_text(encoding='utf8')},
        updates=[{path:note} for path,note in RECORDS],
        hidden={'hidden/test_statement_close.py':(ROOT/'checks.py.txt').read_text(encoding='utf8')},
        facts=[dict(test=f'test_{stage}_{name}',stage=stage,source=RECORDS[stage-1][0],
                    rule=rule,until=4) for stage,name,rule in CHECKS],
        reference=reference, alternate=solution(sources, alternate=True),
        mutants=[{path:change(reference[path], before, after)}
                 for path,before,after,_ in faults],
        mutant_tests=[name for *_,name in faults],
        db_modules=['project_invoice'])
