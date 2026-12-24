# `trytond/modules/incoterm/`
[Index](DIRECTORY.md)

- [`party.xml`](party.xml) — records `ir.ui.view, ir.rule.group, ir.rule`
- [`purchase.py`](purchase.py) — `purchase.purchase, purchase.request.quotation` +1
- [`purchase.xml`](purchase.xml) — records `ir.ui.view`
- [`sale.py`](sale.py) — `sale.sale, sale.opportunity`
- [`sale.xml`](sale.xml) — records `ir.ui.view`
- [`stock.py`](stock.py) — `ShipmentMixin, stock.shipment.in, stock.shipment.in.return` +2
- [`stock.xml`](stock.xml) — records `ir.ui.view`
- [`tryton.cfg`](tryton.cfg) — depends on `company, ir, party`
