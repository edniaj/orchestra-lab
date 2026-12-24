# `trytond/modules/production_work/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`exceptions.py`](exceptions.py) — `PickerError`
- [`message.xml`](message.xml) — records `ir.message`
- [`production.py`](production.py) — `production`
- [`production.xml`](production.xml) — records `ir.ui.view`
- [`routing.py`](routing.py) — `production.routing.operation, production.routing.step`
- [`routing.xml`](routing.xml) — records `ir.ui.view`
- [`tryton.cfg`](tryton.cfg) — depends on `company, ir, product` +3
- [`work.py`](work.py) — `production.work.center.category, production.work.center` +3
- [`work.xml`](work.xml) — records `ir.ui.view, ir.action.act_window` +6
