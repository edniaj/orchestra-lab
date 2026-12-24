# `trytond/modules/stock_shipment_cost/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`carrier.py`](carrier.py) — `carrier`
- [`carrier.xml`](carrier.xml) — records `ir.ui.view`
- [`stock.py`](stock.py) — `stock.move, ShipmentCostMixin, ShipmentOutCostMixin` +2
- [`stock.xml`](stock.xml) — records `ir.ui.view`
- [`stock_reporting_margin.py`](stock_reporting_margin.py) — `AbstractShipmentOutCostMixin` +1
- [`stock_reporting_margin.xml`](stock_reporting_margin.xml) — records `ir.ui.view`
- [`tryton.cfg`](tryton.cfg) — depends on `carrier, ir, product` +1
