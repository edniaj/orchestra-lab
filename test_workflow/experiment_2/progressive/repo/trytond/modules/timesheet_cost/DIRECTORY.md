# `trytond/modules/timesheet_cost/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`company.py`](company.py) — `company.employee, company.employee_cost_price`
- [`company.xml`](company.xml) — records `ir.ui.view, ir.model.access, ir.model.field.access`
- [`message.xml`](message.xml) — records `ir.message`
- [`timesheet.py`](timesheet.py) — `timesheet.line`
- [`timesheet.xml`](timesheet.xml) — records `ir.model.field.access`
- [`tryton.cfg`](tryton.cfg) — depends on `ir, company, party` +1
