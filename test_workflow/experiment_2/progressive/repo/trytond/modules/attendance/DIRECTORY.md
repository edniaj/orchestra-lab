# `trytond/modules/attendance/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`attendance.py`](attendance.py) — `SQLiteStrftime, attendance.line, attendance.period` +2
- [`attendance.xml`](attendance.xml) — records `res.group, res.user-res.group, ir.ui.icon` +9
- [`exceptions.py`](exceptions.py) — `PeriodClosedError, PeriodTransitionError`
- [`ir.py`](ir.py) — `ir.rule`
- [`message.xml`](message.xml) — records `ir.message`
- [`tryton.cfg`](tryton.cfg) — depends on `ir, company`
