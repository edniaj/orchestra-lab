# `trytond/modules/production_routing/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`product.py`](product.py) — `product.product-production.bom, production.lead_time`
- [`product.xml`](product.xml) — records `ir.ui.view`
- [`production.py`](production.py) — `production`
- [`production.xml`](production.xml) — records `ir.ui.view`
- [`routing.py`](routing.py) — `production.routing, production.routing.operation` +2
- [`routing.xml`](routing.xml) — records `ir.ui.view, ir.action.act_window` +2
- [`tryton.cfg`](tryton.cfg) — depends on `ir, production`
