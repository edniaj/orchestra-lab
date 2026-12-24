# Application and repository map

The application checkout contains the Django application in `handoff/`, visible tests in `public/` and additional tests in `exchange/`. The source catalog contains the Django framework and the Tryton server.

## Django

Paths in this section are relative to `django/` unless they start with `django_checkout/`.

- **Configuration and startup.** `conf/` contains settings and defaults. `apps/config.py` defines application configuration and `apps/registry.py` holds the application registry. Management commands live in `core/management/commands/`.
- **HTTP.** `core/handlers/` contains the WSGI and ASGI request handlers. `http/` defines requests and responses. URL patterns and resolvers live in `urls/`, middleware in `middleware/` and generic views in `views/generic/`.
- **Data models.** Under `db/models/`, `base.py` defines `Model`, `fields/` contains field types, `manager.py` defines managers and `query.py` defines `QuerySet`. The `sql/` subdirectory contains query structures and compilers. Transactions live in `db/transaction.py`, database adapters in `db/backends/` and migration machinery in `db/migrations/`.
- **Forms and applications.** `forms/` contains forms, fields and widgets. `template/` contains the template engine. `contrib/` includes the admin, authentication, sessions and static files applications.
- **Tests.** `test/` contains Django's test cases, client and runner. The framework's own test suites are under `django_checkout/tests/`.

## Tryton

Paths in this section are relative to `trytond/`.

- **Server.** `application.py` exposes the application. `wsgi.py` contains the WSGI layer. `protocols/` contains the dispatcher and JSON-RPC and XML-RPC implementations.
- **Models.** `pool.py` defines the class registry. Under `model/`, `model.py` defines the base model, `modelstorage.py` the storage interface, `modelsql.py` SQL persistence and `modelview.py` the view interface. Field definitions live in `fields/` and workflow support in `workflow.py`. `transaction.py` contains transaction management and `backend/` contains PostgreSQL and SQLite adapters.
- **Shared services.** `ir/` contains model metadata, actions, rules and user interface definitions. `res/` contains users and groups. `wizard/` and `report/` contain the wizard and report base classes.
- **Business modules.** `modules/` includes `company/`, `party/`, `product/`, `account/`, `sale/`, `purchase/` and `stock/`. A typical module has a `tryton.cfg` listing dependencies and XML files, registrations in `__init__.py`, Python models, XML records, a `view/` directory and local `tests/`. Server tests live in the top-level `tests/` directory.
