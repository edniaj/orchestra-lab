# `django/middleware/`
[Up](../DIRECTORY.md)

- [`__init__.py`](__init__.py) — empty
- [`cache.py`](cache.py) — `UpdateCacheMiddleware, FetchFromCacheMiddleware` +1
- [`clickjacking.py`](clickjacking.py) — `XFrameOptionsMiddleware`
- [`common.py`](common.py) — `CommonMiddleware, BrokenLinkEmailsMiddleware`
- [`csrf.py`](csrf.py) — `get_token, rotate_token, InvalidTokenFormat` +2
- [`gzip.py`](gzip.py) — `GZipMiddleware`
- [`http.py`](http.py) — `ConditionalGetMiddleware`
- [`locale.py`](locale.py) — `LocaleMiddleware`
- [`security.py`](security.py) — `SecurityMiddleware`
