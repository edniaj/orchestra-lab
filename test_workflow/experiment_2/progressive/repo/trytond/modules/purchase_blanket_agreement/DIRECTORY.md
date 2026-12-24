# `trytond/modules/purchase_blanket_agreement/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`exceptions.py`](exceptions.py) — `BlanketAgreementQuantityWarning` +1
- [`message.xml`](message.xml) — records `ir.message`
- [`product.xml`](product.xml) — records `ir.ui.view`
- [`purchase.py`](purchase.py) — `blanket_agreement_quantity_warning, purchase.configuration` +7
- [`purchase.xml`](purchase.xml) — records `res.group, res.user-res.group, ir.ui.view` +13
- [`tryton.cfg`](tryton.cfg) — depends on `ir, company, product` +3
