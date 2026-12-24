# `trytond/modules/sale_price_list/`
[Index](DIRECTORY.md)

- [`__init__.py`](__init__.py) — `register`
- [`configuration.py`](configuration.py) — `sale.configuration, sale.configuration.sale_price_list`
- [`configuration.xml`](configuration.xml) — records `ir.ui.view`
- [`party.py`](party.py) — `party.party, party.party.sale_price_list`
- [`party.xml`](party.xml) — records `ir.ui.view, ir.model.field.access`
- [`product.py`](product.py) — `product.product, product.price_list, product.sale.context`
- [`product.xml`](product.xml) — records `ir.ui.view`
- [`sale.py`](sale.py) — `sale.sale, sale.line`
- [`sale.xml`](sale.xml) — records `ir.ui.view`
- [`tryton.cfg`](tryton.cfg) — depends on `company, ir, party` +2
