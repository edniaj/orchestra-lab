# `trytond/modules/company/`
[Index](DIRECTORY.md)

- [`__init__.py`](__init__.py) — `register`
- [`company.py`](company.py) — `company.company, company.employee` +3
- [`company.xml`](company.xml) — records `res.group, res.user-res.group, ir.ui.icon` +9
- [`ir.py`](ir.py) — `ir.sequence, ir.sequence.strict, ir.date` +4
- [`ir.xml`](ir.xml) — records `ir.ui.view, ir.rule.group, ir.rule`
- [`model.py`](model.py) — `CompanyMultiValueMixin, CompanyValueMixin, employee_field` +2
- [`party.py`](party.py) — `party.configuration, party.configuration.party_lang` +7
- [`res.py`](res.py) — `res.user-company.company, res.user-company.employee` +1
- [`tryton.cfg`](tryton.cfg) — depends on `currency, ir, party` +1
