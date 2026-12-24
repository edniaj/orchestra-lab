# `trytond/modules/account_payment_sepa/`
[Index](DIRECTORY.md)

- [`__init__.py`](__init__.py) — `register`
- [`account.py`](account.py) — `account.configuration` +1
- [`account.xml`](account.xml) — records `ir.action.act_window.domain, ir.ui.view`
- [`exceptions.py`](exceptions.py) — `PartyIdentificationdError`
- [`message.xml`](message.xml) — records `ir.message`
- [`party.py`](party.py) — `party.party, party.party.reception_direct_debit` +2
- [`party.xml`](party.xml) — records `ir.ui.view, ir.action.act_window` +2
- [`payment.py`](payment.py) — `account.payment.journal, remove_comment` +4
- [`payment.xml`](payment.xml) — records `ir.ui.view, ir.action.act_window` +10
- [`sepa_handler.py`](sepa_handler.py) — `SEPAHandler, CAMT054`
