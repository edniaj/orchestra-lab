# `trytond/modules/web_user/`
[Up](../DIRECTORY.md)

- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`exceptions.py`](exceptions.py) — `UserValidationError`
- [`ir.py`](ir.py) — `ir.email, ir.email.template`
- [`message.xml`](message.xml) — records `ir.message`
- [`party.py`](party.py) — `party.replace, party.erase`
- [`tryton.cfg`](tryton.cfg) — depends on `ir, party`
- [`user.py`](user.py) — `web.user, web.user-party.party.secondary` +4
- [`user.xml`](user.xml) — records `ir.ui.view, ir.action.act_window` +5
