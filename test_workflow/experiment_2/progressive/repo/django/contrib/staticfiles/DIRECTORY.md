# `django/contrib/staticfiles/`
[Up](../DIRECTORY.md)

- [`management/`](management/DIRECTORY.md)
- [`__init__.py`](__init__.py) — empty
- [`apps.py`](apps.py) — `StaticFilesConfig`
- [`checks.py`](checks.py) — `check_finders, check_storages`
- [`finders.py`](finders.py) — `BaseFinder, FileSystemFinder, AppDirectoriesFinder` +5
- [`handlers.py`](handlers.py) — `StaticFilesHandlerMixin, StaticFilesHandler` +1
- [`storage.py`](storage.py) — `StaticFilesStorage, HashedFilesMixin, ManifestFilesMixin` +2
- [`testing.py`](testing.py) — `StaticLiveServerTestCase`
- [`urls.py`](urls.py) — `staticfiles_urlpatterns`
- [`utils.py`](utils.py) — `matches_patterns, get_files, check_settings`
- [`views.py`](views.py) — `serve`
