# `trytond/modules/stock_lot_unit/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`exceptions.py`](exceptions.py) — `LotUnitQuantityError`
- [`message.xml`](message.xml) — records `ir.message`
- [`product.py`](product.py) — `product.template, product.product`
- [`product.xml`](product.xml) — records `ir.ui.view`
- [`stock.py`](stock.py) — `LotUnitMixin, stock.lot, stock.move.add.lots.start.lot` +9
- [`stock.xml`](stock.xml) — records `ir.ui.view`
- [`tryton.cfg`](tryton.cfg) — depends on `ir, res, product` +2
