# `trytond/modules/timesheet/`
[Index](DIRECTORY.md)

- [`__init__.py`](__init__.py) — `register`
- [`exceptions.py`](exceptions.py) — `CompanyValidationError, DurationValidationError`
- [`ir.py`](ir.py) — `ir.rule`
- [`line.py`](line.py) — `timesheet.line, timesheet.line.enter.start` +5
- [`line.xml`](line.xml) — records `ir.ui.view, ir.action.act_window` +6
- [`message.xml`](message.xml) — records `ir.message`
- [`routes.py`](routes.py) — `timesheet_employees, timesheet_works, timesheet_lines` +1
- [`timesheet.xml`](timesheet.xml) — records `res.group, res.user-res.group, ir.ui.icon` +1
- [`tryton.cfg`](tryton.cfg) — depends on `company, company_work_time, ir` +1
- [`user.py`](user.py) — `res.user.application`
