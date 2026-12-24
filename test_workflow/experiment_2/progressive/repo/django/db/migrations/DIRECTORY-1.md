# `django/db/migrations/`
[Index](DIRECTORY.md)

- [`__init__.py`](__init__.py) — `Migration, swappable_dependency`
- [`autodetector.py`](autodetector.py) — `OperationDependency, MigrationAutodetector`
- [`exceptions.py`](exceptions.py) — `AmbiguityError, BadMigrationError, CircularDependencyError` +6
- [`executor.py`](executor.py) — `MigrationExecutor`
- [`graph.py`](graph.py) — `Node, DummyNode, MigrationGraph`
- [`loader.py`](loader.py) — `MigrationLoader`
- [`migration.py`](migration.py) — `Migration, SwappableTuple, swappable_dependency`
- [`optimizer.py`](optimizer.py) — `MigrationOptimizer`
- [`questioner.py`](questioner.py) — `MigrationQuestioner, InteractiveMigrationQuestioner` +1
- [`recorder.py`](recorder.py) — `MigrationRecorder`
