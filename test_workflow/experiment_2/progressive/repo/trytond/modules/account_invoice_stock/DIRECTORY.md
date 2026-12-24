# `trytond/modules/account_invoice_stock/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`account.py`](account.py) — `account.invoice, account.invoice.line-stock.move` +1
- [`account.xml`](account.xml) — records `ir.ui.view, ir.model.access`
- [`stock.py`](stock.py) — `stock.move, stock.shipment.out`
- [`stock.xml`](stock.xml) — records `ir.ui.view`
- [`tryton.cfg`](tryton.cfg) — depends on `account_invoice, stock, ir` +1
