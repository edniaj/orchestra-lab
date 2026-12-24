# `trytond/modules/web_shop_vue_storefront/`
[Index](DIRECTORY.md)

- [`__init__.py`](__init__.py) — `register`
- [`carrier.py`](carrier.py) — `carrier`
- [`exceptions.py`](exceptions.py) — `LoginException, NotFound, BadRequest`
- [`ir.py`](ir.py) — `ir.cron`
- [`message.xml`](message.xml) — records `ir.message`
- [`party.py`](party.py) — `party.address, party.identifier`
- [`product.py`](product.py) — `product.product, product.template, product.category` +1
- [`routes.py`](routes.py) — `route`
- [`sale.py`](sale.py) — `sale.sale, sale.line`
- [`tryton.cfg`](tryton.cfg) — depends on `ir, party, product` +3
- [`web.py`](web.py) — `migrate_doc_type, VSFElasticsearch, join_name` +7
- [`web.xml`](web.xml) — records `ir.ui.view, ir.cron`
