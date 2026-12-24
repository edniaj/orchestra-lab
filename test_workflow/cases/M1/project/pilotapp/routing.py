from contextvars import ContextVar

from django.http import HttpResponseBadRequest

STORES = {"north.test": "default", "south.test": "other"}
_current_store = ContextVar("current_store", default=None)


def select_store(get_response):
    def middleware(request):
        host = request.get_host().partition(":")[0].lower()
        if host not in STORES:
            return HttpResponseBadRequest("Unknown store")
        token = _current_store.set(STORES[host])
        try:
            return get_response(request)
        finally:
            _current_store.reset(token)

    return middleware


class StoreRouter:
    def db_for_read(self, model, **hints):
        return _current_store.get()

    def db_for_write(self, model, **hints):
        return _current_store.get()
