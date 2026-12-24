# Requests and views

The [ASGI](../django/core/handlers/asgi.py) and [WSGI](../django/core/handlers/wsgi.py) handlers share [BaseHandler](../django/core/handlers/base.py). The [URL functions](../django/urls/base.py) use the same resolver machinery for matching and reversing.

| Area | Source | Documentation | Tests |
| --- | --- | --- | --- |
| HTTP objects | [Requests and responses](../django/http/) | [ref/request-response.txt](../docs/ref/request-response.txt) | [httpwrappers](../tests/httpwrappers) |
| Middleware | [Built-in middleware](../django/middleware/) | [ref/middleware.txt](../docs/ref/middleware.txt) | [middleware](../tests/middleware) |
| URL matching | [URLResolver](../django/urls/resolvers.py) | [topics/http/urls.txt](../docs/topics/http/urls.txt) | [urlpatterns](../tests/urlpatterns) |
| Reverse lookup | [reverse](../django/urls/base.py) | [ref/urlresolvers.txt](../docs/ref/urlresolvers.txt) | [urlpatterns_reverse](../tests/urlpatterns_reverse) |
| Class-based views | [Generic views](../django/views/generic/) | [topics/class-based-views/index.txt](../docs/topics/class-based-views/index.txt) | [generic_views](../tests/generic_views) |
