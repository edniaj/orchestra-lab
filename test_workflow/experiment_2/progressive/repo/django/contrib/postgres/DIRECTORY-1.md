# `django/contrib/postgres/`
[Index](DIRECTORY.md)

- [`__init__.py`](__init__.py) — empty
- [`apps.py`](apps.py) — `uninstall_if_needed, PostgresConfig`
- [`constraints.py`](constraints.py) — `ExclusionConstraintExpression, ExclusionConstraint`
- [`expressions.py`](expressions.py) — `ArraySubquery`
- [`functions.py`](functions.py) — `RandomUUID, TransactionNow`
- [`indexes.py`](indexes.py) — `PostgresIndex, BloomIndex, BrinIndex` +6
- [`lookups.py`](lookups.py) — `DataContains, ContainedBy, Overlap` +8
- [`operations.py`](operations.py) — `CreateExtension, BloomExtension, BtreeGinExtension` +14
- [`search.py`](search.py) — `SearchVectorExact, SearchVectorField, SearchQueryField` +17
- [`serializers.py`](serializers.py) — `RangeSerializer`
