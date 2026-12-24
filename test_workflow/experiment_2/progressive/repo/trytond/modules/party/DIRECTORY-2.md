# `trytond/modules/party/`
[Index](DIRECTORY.md)

- [`contact_mechanism.xml`](contact_mechanism.xml) — records `ir.ui.view, ir.action.act_window` +1
- [`country.py`](country.py) — `country.postal_code`
- [`exceptions.py`](exceptions.py) — `InvalidIdentifierCode, InvalidPhoneNumber, InvalidEMail` +4
- [`ir.py`](ir.py) — `ir.email, ir.email.template`
- [`ir.xml`](ir.xml) — records `ir.ui.view`
- [`message.xml`](message.xml) — records `ir.message`
- [`party.py`](party.py) — `party.party, party.party.lang, party.party-party.category` +8
- [`party.xml`](party.xml) — records `res.group, res.user-res.group, ir.ui.icon` +11
- [`tryton.cfg`](tryton.cfg) — depends on `country, ir, res`
