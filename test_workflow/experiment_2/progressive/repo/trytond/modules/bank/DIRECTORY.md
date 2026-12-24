# `trytond/modules/bank/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`bank.py`](bank.py) — `bank, bank.account, bank.account.number` +1
- [`bank.xml`](bank.xml) — records `res.group, res.user-res.group, ir.ui.icon` +4
- [`exceptions.py`](exceptions.py) — `IBANValidationError, InvalidBIC, AccountValidationError`
- [`message.xml`](message.xml) — records `ir.message`
- [`party.py`](party.py) — `party.party, party.replace`
- [`party.xml`](party.xml) — records `ir.ui.view, ir.model.field.access`
- [`tryton.cfg`](tryton.cfg) — depends on `ir, party, currency`
