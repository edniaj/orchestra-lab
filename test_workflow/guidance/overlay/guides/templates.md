# Templates and rendering

The [loader API](../django/template/loader.py) supports multiple template backends. Django’s own template language has its [engine](../django/template/engine.py), [context objects](../django/template/context.py) and [tag registration API](../django/template/library.py).

| Area | Source | Documentation | Tests |
| --- | --- | --- | --- |
| Backend interfaces | [Backends](../django/template/backends/) | [topics/templates.txt](../docs/topics/templates.txt) | [template_backends](../tests/template_backends) |
| Template discovery | [Loaders](../django/template/loaders/) | [ref/templates/api.txt](../docs/ref/templates/api.txt) | [template_tests/test_loaders.py](../tests/template_tests/test_loaders.py) |
| Parsing | [Parser](../django/template/base.py) | [ref/templates/language.txt](../docs/ref/templates/language.txt) | [template_tests/test_parser.py](../tests/template_tests/test_parser.py) |
| Built-in tags | [Default tags](../django/template/defaulttags.py) | [ref/templates/builtins.txt](../docs/ref/templates/builtins.txt) | [template_tests/syntax_tests](../tests/template_tests/syntax_tests) |
| Built-in filters | [Default filters](../django/template/defaultfilters.py) | [ref/templates/builtins.txt](../docs/ref/templates/builtins.txt) | [template_tests/filter_tests](../tests/template_tests/filter_tests) |
