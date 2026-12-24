# `trytond/modules/account_stock_landed_cost/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`account.py`](account.py) — `account.configuration` +10
- [`account.xml`](account.xml) — records `ir.sequence.type, ir.sequence.type-res.group, ir.sequence` +10
- [`exceptions.py`](exceptions.py) — `NoMoveWarning, FilterUnusedWarning`
- [`message.xml`](message.xml) — records `ir.message`
- [`product.py`](product.py) — `product.template, product.product`
- [`product.xml`](product.xml) — records `ir.ui.view`
- [`stock.py`](stock.py) — `stock.move`
- [`stock.xml`](stock.xml) — records `ir.ui.view`
- [`tryton.cfg`](tryton.cfg) — depends on `account, account_invoice, ir` +3
