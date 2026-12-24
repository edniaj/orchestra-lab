# Files, cache, mail and localization

The [core package](../django/core/) contains framework services. The [static files app](../django/contrib/staticfiles/) includes [finders](../django/contrib/staticfiles/finders.py) and [storage classes](../django/contrib/staticfiles/storage.py). Translation and time zone utilities live under `django/utils/`.

| Area | Source | Documentation | Tests |
| --- | --- | --- | --- |
| File storage | [Storage](../django/core/files/storage/base.py) | [ref/files/storage.txt](../docs/ref/files/storage.txt) | [file_storage](../tests/file_storage) |
| Static assets | [Static files app](../django/contrib/staticfiles/) | [ref/contrib/staticfiles.txt](../docs/ref/contrib/staticfiles.txt) | [staticfiles_tests](../tests/staticfiles_tests) |
| Caching | [CacheHandler](../django/core/cache/__init__.py) | [topics/cache.txt](../docs/topics/cache.txt) | [cache](../tests/cache) |
| Email | [EmailMessage](../django/core/mail/message.py) | [topics/email.txt](../docs/topics/email.txt) | [mail](../tests/mail) |
| Translation | [Translation API](../django/utils/translation/) | [topics/i18n/translation.txt](../docs/topics/i18n/translation.txt) | [i18n](../tests/i18n) |
| Time zones | [Time zone utilities](../django/utils/timezone.py) | [topics/i18n/timezones.txt](../docs/topics/i18n/timezones.txt) | [timezones](../tests/timezones) |
