# `trytond/modules/sale/`
[Index](DIRECTORY.md)

- [`__init__.py`](__init__.py) — `register`
- [`configuration.py`](configuration.py) — `get_sale_methods, default_func, sale.configuration` +2
- [`configuration.xml`](configuration.xml) — records `ir.ui.menu-res.group, ir.ui.view, ir.action.act_window` +2
- [`exceptions.py`](exceptions.py) — `SaleValidationError, SaleQuotationError, SaleConfirmError` +2
- [`invoice.py`](invoice.py) — `process_sale, account.invoice, account.invoice.line`
- [`invoice.xml`](invoice.xml) — records `ir.action.act_window, ir.action.keyword, ir.model.access`
- [`message.xml`](message.xml) — records `ir.message`
- [`party.py`](party.py) — `get_sale_methods, party.party, party.party.sale_method` +3
