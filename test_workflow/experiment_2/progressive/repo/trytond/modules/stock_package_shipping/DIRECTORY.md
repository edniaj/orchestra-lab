# `trytond/modules/stock_package_shipping/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`carrier.py`](carrier.py) — `carrier`
- [`carrier.xml`](carrier.xml) — records `ir.ui.view`
- [`exceptions.py`](exceptions.py) — `PackWarning, PackingValidationError`
- [`message.xml`](message.xml) — records `ir.message`
- [`stock.py`](stock.py) — `stock.package, ShippingMixin, stock.shipment.out` +4
- [`stock.xml`](stock.xml) — records `ir.ui.view, ir.model.button, ir.action.wizard` +2
- [`tryton.cfg`](tryton.cfg) — depends on `ir, res, carrier` +6
