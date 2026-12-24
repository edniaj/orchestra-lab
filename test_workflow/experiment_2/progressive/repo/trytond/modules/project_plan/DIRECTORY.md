# `trytond/modules/project_plan/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`allocation.py`](allocation.py) — `project.allocation`
- [`allocation.xml`](allocation.xml) — records `ir.ui.view`
- [`tryton.cfg`](tryton.cfg) — depends on `ir, company, project` +1
- [`work.py`](work.py) — `intfloor, project.work, project.predecessor_successor` +1
- [`work.xml`](work.xml) — records `ir.ui.view, ir.action.wizard, ir.action.keyword`
