# `trytond/modules/account_dunning/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`account.py`](account.py) — `account.configuration` +2
- [`account.xml`](account.xml) — records `ir.ui.view, ir.model.access`
- [`dunning.py`](dunning.py) — `account.dunning.procedure, account.dunning.level` +6
- [`dunning.xml`](dunning.xml) — records `res.group, res.user-res.group, ir.ui.view` +10
- [`message.xml`](message.xml) — records `ir.message`
- [`party.py`](party.py) — `party.party, party.party.dunning_procedure`
- [`party.xml`](party.xml) — records `ir.ui.view`
- [`tryton.cfg`](tryton.cfg) — depends on `account, company, ir` +2
