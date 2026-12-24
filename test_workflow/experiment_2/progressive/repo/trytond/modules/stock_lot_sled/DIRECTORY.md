# `trytond/modules/stock_lot_sled/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`exceptions.py`](exceptions.py) — `LotExpiredError, LotExpiredWarning`
- [`message.xml`](message.xml) — records `ir.message`
- [`product.py`](product.py) — `product.template, product.product`
- [`product.xml`](product.xml) — records `ir.ui.view`
- [`stock.py`](stock.py) — `stock.configuration, stock.location.lot.shelf_life` +5
- [`stock.xml`](stock.xml) — records `res.group, res.user-res.group, ir.ui.view`
- [`tryton.cfg`](tryton.cfg) — depends on `ir, product, stock` +1
