# `trytond/modules/account_budget/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`account.py`](account.py) — `AmountMixin, BudgetMixin, BudgetLineMixin` +10
- [`account.xml`](account.xml) — records `res.group, res.user-res.group, ir.ui.menu-res.group` +9
- [`exceptions.py`](exceptions.py) — `BudgetValidationError`
- [`message.xml`](message.xml) — records `ir.message`
- [`tryton.cfg`](tryton.cfg) — depends on `account, company, currency`
