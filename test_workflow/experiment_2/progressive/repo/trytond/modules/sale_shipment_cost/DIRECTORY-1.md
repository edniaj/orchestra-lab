# `trytond/modules/sale_shipment_cost/`
[Index](DIRECTORY.md)

- [`__init__.py`](__init__.py) — `register`
- [`account.py`](account.py) — `account.invoice.line`
- [`exceptions.py`](exceptions.py) — `InvoiceShipmentCostError`
- [`message.xml`](message.xml) — records `ir.message`
- [`party.py`](party.py) — `get_sale_methods, party.party, party.party.sale_method`
- [`party.xml`](party.xml) — records `ir.ui.view, ir.model.field.access`
- [`sale.py`](sale.py) — `get_sale_methods, sale.configuration` +5
- [`sale.xml`](sale.xml) — records `ir.ui.view`
- [`stock.py`](stock.py) — `ShipmentCostSaleMixin, stock.shipment.cost_sale` +1
- [`stock.xml`](stock.xml) — records `ir.ui.view`
- [`tryton.cfg`](tryton.cfg) — depends on `account_invoice, carrier, currency` +6
