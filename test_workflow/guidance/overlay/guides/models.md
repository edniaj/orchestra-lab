# Models and queries

The [models package](../django/db/models/__init__.py) exports names from several modules. The public query API uses an internal [Query](../django/db/models/sql/query.py) and [SQL compiler](../django/db/models/sql/compiler.py).

| Area | Source | Documentation | Tests |
| --- | --- | --- | --- |
| Model instances | [Model](../django/db/models/base.py) | [ref/models/instances.txt](../docs/ref/models/instances.txt) | [basic](../tests/basic) |
| Field types | [Field](../django/db/models/fields/__init__.py) | [ref/models/fields.txt](../docs/ref/models/fields.txt) | [model_fields](../tests/model_fields) |
| Relationships | [Related fields](../django/db/models/fields/related.py) | [ref/models/relations.txt](../docs/ref/models/relations.txt) | [many_to_many](../tests/many_to_many) |
| Queries | [QuerySet](../django/db/models/query.py) | [ref/models/querysets.txt](../docs/ref/models/querysets.txt) | [queries](../tests/queries) |
| Expressions | [Expressions](../django/db/models/expressions.py) | [ref/models/expressions.txt](../docs/ref/models/expressions.txt) | [expressions](../tests/expressions) |
