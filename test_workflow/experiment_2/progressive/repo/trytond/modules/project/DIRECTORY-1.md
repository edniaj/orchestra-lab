# `trytond/modules/project/`
[Index](DIRECTORY.md)

- [`__init__.py`](__init__.py) — `register`
- [`exceptions.py`](exceptions.py) — `WorkValidationError, WorkProgressValidationError`
- [`ir.py`](ir.py) — `ir.action.act_window`
- [`message.xml`](message.xml) — records `ir.message`
- [`party.py`](party.py) — `party.replace, party.erase`
- [`project.xml`](project.xml) — records `res.group, res.user-res.group, ir.ui.icon` +1
- [`timesheet.py`](timesheet.py) — `timesheet.line, timesheet.work`
- [`timesheet.xml`](timesheet.xml) — records `ir.action.act_window, ir.action.keyword`
- [`tryton.cfg`](tryton.cfg) — depends on `company, company_work_time, ir` +2
- [`work.py`](work.py) — `project.work.status, project.work`
