# `trytond/modules/sale_complaint/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`account.py`](account.py) — `account.invoice.line`
- [`complaint.py`](complaint.py) — `sale.complaint.type, sale.complaint, sale.complaint.action` +2
- [`complaint.xml`](complaint.xml) — records `ir.ui.view, ir.action.act_window` +8
- [`message.xml`](message.xml) — records `ir.message`
- [`party.xml`](party.xml) — records `ir.ui.view`
- [`sale.py`](sale.py) — `sale.configuration, sale.configuration.sequence, sale.sale`
- [`sale.xml`](sale.xml) — records `ir.ui.icon, ir.ui.view, ir.sequence.type` +2
- [`tryton.cfg`](tryton.cfg) — depends on `account_invoice, company, ir` +2
