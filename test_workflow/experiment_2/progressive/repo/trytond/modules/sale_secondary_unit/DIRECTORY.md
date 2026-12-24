# `trytond/modules/sale_secondary_unit/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`account.py`](account.py) — `account.invoice.line`
- [`message.xml`](message.xml) — records `ir.message`
- [`product.py`](product.py) — `SaleSecondaryMixin, product.template, product.product` +1
- [`product.xml`](product.xml) — records `ir.ui.view`
- [`sale.py`](sale.py) — `sale.line, sale.opportunity.line` +1
- [`sale.xml`](sale.xml) — records `ir.ui.view`
- [`stock.py`](stock.py) — `stock.move`
- [`stock.xml`](stock.xml) — records `ir.ui.view`
- [`tryton.cfg`](tryton.cfg) — depends on `account_invoice, ir, product` +2
