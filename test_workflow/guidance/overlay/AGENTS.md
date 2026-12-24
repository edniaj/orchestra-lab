# Django repository map

The [django package](django/) contains the framework. Its directory names generally follow Python import paths. A package’s `__init__.py` can export classes and functions defined in neighboring modules. [Core](django/core/) contains shared services and command infrastructure. [Contrib](django/contrib/) contains optional applications with their own models, views, templates and other resources.

The [documentation index](docs/index.txt) links to the local manuals. [Topics](docs/topics/) explain how features work together. The [reference](docs/ref/) lists APIs and settings. [How-to guides](docs/howto/) cover specific tasks, and [internals](docs/internals/) contains contributor documentation.

## Topic guides

Each guide pairs source locations with documentation and test coverage. Links are relative to the file containing them.

- [Configuration, applications, management commands and checks](guides/startup.md)
- [Models, fields and queries](guides/models.md)
- [Database backends, transactions and migrations](guides/databases.md)
- [HTTP requests, URL routing, middleware and views](guides/requests.md)
- [Forms, widgets and validation](guides/forms.md)
- [Templates, tags and filters](guides/templates.md)
- [Authentication, sessions, admin and other bundled apps](guides/applications.md)
- [Files, caching, email and localization](guides/services.md)
- [Testing infrastructure and utilities](guides/testing.md)

## Django’s test suite

The [tests directory](tests/) groups Python tests by feature. A test package may include its own models, URL configuration and templates. [JavaScript tests](js_tests/) live separately.

The [suite README](tests/README.rst) describes setup. From `tests/`, the Python entry point is [runtests.py](tests/runtests.py). It accepts test package names and dotted labels for modules, classes and methods. The [bundled settings](tests/test_sqlite.py) use SQLite. The [unit test guide](docs/internals/contributing/writing-code/unit-tests.txt) covers label syntax, optional dependencies, other database settings and backend-specific skips.
