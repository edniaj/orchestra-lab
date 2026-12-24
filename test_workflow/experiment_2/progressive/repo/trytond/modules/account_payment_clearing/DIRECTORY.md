# `trytond/modules/account_payment_clearing/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`account.py`](account.py) — `account.move, account.move.reconciliation`
- [`ir.py`](ir.py) — `ir.cron`
- [`payment.py`](payment.py) — `account.payment.journal, cancel_clearing_move` +4
- [`payment.xml`](payment.xml) — records `ir.ui.view, ir.action.wizard, ir.model.button` +1
- [`statement.py`](statement.py) — `account.payment, account.payment.group, account.statement` +2
- [`tryton.cfg`](tryton.cfg) — depends on `company, account, account_payment` +1
