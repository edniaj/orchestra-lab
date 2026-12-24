# `trytond/modules/stock_lot/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`ir.xml`](ir.xml) — records `ir.sequence.type, ir.sequence.type-res.group`
- [`message.xml`](message.xml) — records `ir.message`
- [`product.py`](product.py) — `product.configuration` +3
- [`product.xml`](product.xml) — records `ir.ui.view`
- [`stock.py`](stock.py) — `check_no_move, LotMixin, stock.lot` +21
- [`stock.xml`](stock.xml) — records `ir.ui.view, ir.action.act_window` +7
- [`tryton.cfg`](tryton.cfg) — depends on `ir, product, stock`
