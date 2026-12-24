# `trytond/modules/project_invoice/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`exceptions.py`](exceptions.py) — `InvoicingError`
- [`invoice.py`](invoice.py) — `account.invoice.line`
- [`message.xml`](message.xml) — records `ir.message`
- [`project.py`](project.py) — `Effort, Progress, Timesheet` +3
- [`project.xml`](project.xml) — records `res.group, res.user-res.group, ir.ui.view` +6
- [`timesheet.py`](timesheet.py) — `timesheet.line`
- [`timesheet.xml`](timesheet.xml) — records `ir.ui.view, ir.action.act_window, ir.action.keyword` +1
- [`tryton.cfg`](tryton.cfg) — depends on `currency, ir, project` +6
