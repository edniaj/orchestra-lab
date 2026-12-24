# `trytond/modules/stock_supply_production/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`message.xml`](message.xml) — records `ir.message`
- [`product.py`](product.py) — `product.product`
- [`production.py`](production.py) — `production.configuration` +2
- [`production.xml`](production.xml) — records `ir.ui.view, ir.action.act_window` +1
- [`stock.py`](stock.py) — `stock.order_point, stock.location.lead_time, stock.supply`
- [`stock.xml`](stock.xml) — records `ir.action.act_window.domain`
- [`tryton.cfg`](tryton.cfg) — depends on `ir, product, production` +2
