# Testing infrastructure

The [repository runner](../tests/runtests.py) prepares the environment for Django’s own suite. The [testing overview](../docs/topics/testing/overview.txt) describes the framework’s testing API for applications.

| Area | Source | Documentation | Tests |
| --- | --- | --- | --- |
| Test discovery | [DiscoverRunner](../django/test/runner.py) | [topics/testing/advanced.txt](../docs/topics/testing/advanced.txt) | [test_runner](../tests/test_runner) |
| Test classes | [TestCase and related classes](../django/test/testcases.py) | [topics/testing/tools.txt](../docs/topics/testing/tools.txt) | [test_utils](../tests/test_utils) |
| Simulated requests | [Client and RequestFactory](../django/test/client.py) | [topics/testing/tools.txt](../docs/topics/testing/tools.txt) | [test_client](../tests/test_client) |
| Test helpers | [Utilities](../django/test/utils.py) | [topics/testing/tools.txt](../docs/topics/testing/tools.txt) | [test_utils](../tests/test_utils) |
