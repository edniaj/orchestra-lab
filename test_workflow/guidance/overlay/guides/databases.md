# Databases and migrations

The [backend directory](../django/db/backends/) holds shared interfaces in `base/` and database-specific implementations in sibling packages. [MigrationExecutor](../django/db/migrations/executor.py) plans and applies migrations.

| Area | Source | Documentation | Tests |
| --- | --- | --- | --- |
| Backend capabilities | [Feature flags](../django/db/backends/base/features.py) | [ref/databases.txt](../docs/ref/databases.txt) | [backends](../tests/backends) |
| Transactions | [Transaction API](../django/db/transaction.py) | [topics/db/transactions.txt](../docs/topics/db/transactions.txt) | [transactions](../tests/transactions) |
| Schema changes | [BaseDatabaseSchemaEditor](../django/db/backends/base/schema.py) | [ref/schema-editor.txt](../docs/ref/schema-editor.txt) | [schema](../tests/schema) |
| Migration state | [ProjectState](../django/db/migrations/state.py) | [topics/migrations.txt](../docs/topics/migrations.txt) | [migrations/test_state.py](../tests/migrations/test_state.py) |
| Migration operations | [Operation classes](../django/db/migrations/operations/) | [ref/migration-operations.txt](../docs/ref/migration-operations.txt) | [migrations/test_operations.py](../tests/migrations/test_operations.py) |
