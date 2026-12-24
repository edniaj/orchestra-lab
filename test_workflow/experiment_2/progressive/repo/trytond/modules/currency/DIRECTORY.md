# `trytond/modules/currency/`
[Up](../DIRECTORY.md)

- [`scripts/`](scripts/DIRECTORY.md)
- [`tests/`](tests/DIRECTORY.md)
- [`view/`](view/DIRECTORY.md)
- [`__init__.py`](__init__.py) — `register`
- [`currency.py`](currency.py) — `currency.currency, currency.currency.rate, CronFetchError` +2
- [`currency.xml`](currency.xml) — records `res.group, res.user-res.group, ir.ui.icon` +7
- [`ecb.py`](ecb.py) — `RatesNotAvailableError, UnsupportedCurrencyError` +1
- [`exceptions.py`](exceptions.py) — `RateError`
- [`fields.py`](fields.py) — `Monetary`
- [`ir.py`](ir.py) — `ir.configuration, ir.cron`
- [`message.xml`](message.xml) — records `ir.message`
- [`tryton.cfg`](tryton.cfg) — depends on `ir, res`
