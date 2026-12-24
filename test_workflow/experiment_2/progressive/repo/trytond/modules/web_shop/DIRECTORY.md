# `trytond/modules/web_shop/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`message.xml`](message.xml) — records `ir.message`
- [`product.py`](product.py) — `product.template, product.product, product.category` +2
- [`product.xml`](product.xml) — records `ir.ui.view`
- [`sale.py`](sale.py) — `sale.sale`
- [`sale.xml`](sale.xml) — records `ir.ui.view`
- [`tryton.cfg`](tryton.cfg) — depends on `account, company, currency` +5
- [`web.py`](web.py) — `Many2ManyInactive, Inactivate, web.shop` +5
- [`web.xml`](web.xml) — records `ir.ui.view, ir.action.act_window` +4
