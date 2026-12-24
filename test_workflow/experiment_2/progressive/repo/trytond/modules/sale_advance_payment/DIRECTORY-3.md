# `trytond/modules/sale_advance_payment/`
[Index](DIRECTORY.md)

- [`minimal_chart_sl.xml`](minimal_chart_sl.xml) — records `account.account.type.template, account.account.template`
- [`sale.py`](sale.py) — `sale.advance_payment_term, sale.advance_payment_term.line` +5
- [`sale.xml`](sale.xml) — records `ir.ui.view, ir.action.act_window, ir.action.keyword` +2
- [`stock.py`](stock.py) — `stock.shipment.out`
- [`tryton.cfg`](tryton.cfg) — depends on `account, account_invoice, ir` +2
