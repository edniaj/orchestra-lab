# `trytond/res/`
[Index](DIRECTORY.md)

- [`__init__.py`](__init__.py) — `register`
- [`exceptions.py`](exceptions.py) — `DeleteError, PasswordError, UserValidationError`
- [`group.py`](group.py) — `MenuMany2Many, res.group`
- [`group.xml`](group.xml) — records `res.group, ir.ui.view, ir.action.act_window` +2
- [`ir.py`](ir.py) — `ir.ui.menu, ir.ui.menu-res.group, ir.action-res.group` +19
- [`ir.xml`](ir.xml) — records `ir.model.access, ir.rule.group, ir.rule` +5
- [`message.xml`](message.xml) — records `ir.message`
- [`res.xml`](res.xml) — records
- [`routes.py`](routes.py) — `user_application`
- [`tryton.cfg`](tryton.cfg) — depends on `ir`
- [`user.py`](user.py) — `gen_password, PasswordError, DeleteError` +11
