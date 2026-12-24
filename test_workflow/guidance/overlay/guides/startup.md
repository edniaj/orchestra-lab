# Configuration and startup

Django’s [setup function](../django/__init__.py) configures logging and populates the app registry. [Default settings](../django/conf/global_settings.py) live alongside the code that reads project settings.

| Area | Source | Documentation | Tests |
| --- | --- | --- | --- |
| Settings access | [LazySettings](../django/conf/__init__.py) | [ref/settings.txt](../docs/ref/settings.txt) | [settings_tests](../tests/settings_tests) |
| Application registration | [Apps](../django/apps/registry.py) | [ref/applications.txt](../docs/ref/applications.txt) | [apps](../tests/apps) |
| Command discovery | [ManagementUtility](../django/core/management/__init__.py) | [ref/django-admin.txt](../docs/ref/django-admin.txt) | [user_commands](../tests/user_commands) |
| System checks | [CheckRegistry](../django/core/checks/registry.py) | [ref/checks.txt](../docs/ref/checks.txt) | [check_framework](../tests/check_framework) |
| Signals | [Signal](../django/dispatch/dispatcher.py) | [topics/signals.txt](../docs/topics/signals.txt) | [dispatch](../tests/dispatch) |
