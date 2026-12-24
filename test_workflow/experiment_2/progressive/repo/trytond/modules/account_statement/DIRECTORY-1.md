# `trytond/modules/account_statement/`
[Index](DIRECTORY.md)

- [`__init__.py`](__init__.py) — `register`
- [`account.py`](account.py) — `account.journal, account.move, account.move.line`
- [`account.xml`](account.xml) — records `account.journal`
- [`exceptions.py`](exceptions.py) — `ImportStatementError, StatementValidateError` +2
- [`journal.py`](journal.py) — `account.statement.journal`
- [`journal.xml`](journal.xml) — records `ir.ui.view, ir.action.act_window` +4
- [`message.xml`](message.xml) — records `ir.message`
- [`party.py`](party.py) — `party.replace`
- [`statement.py`](statement.py) — `Unequal, account.statement, origin_mixin` +7
- [`statement.xml`](statement.xml) — records `res.group, res.user-res.group, ir.ui.view` +12
