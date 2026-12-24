# `trytond/modules/purchase_request/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`exceptions.py`](exceptions.py) — `PurchaseWarehouseWarning`
- [`message.xml`](message.xml) — records `ir.message`
- [`party.py`](party.py) — `party.replace`
- [`purchase.py`](purchase.py) — `process_request, purchase.purchase, purchase.line`
- [`purchase.xml`](purchase.xml) — records `ir.ui.view, ir.action.act_window, ir.action.keyword`
- [`purchase_request.py`](purchase_request.py) — `purchase.request` +4
- [`purchase_request.xml`](purchase_request.xml) — records `res.group, res.user-res.group, ir.ui.view` +11
- [`tryton.cfg`](tryton.cfg) — depends on `ir, purchase, product`
