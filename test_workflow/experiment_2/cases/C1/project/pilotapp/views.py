import json
from datetime import date

from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET, require_POST

from . import intake, statements
from .models import Order, Shop
from .portal import snapshot


@require_POST
def events(request, shop, ref):
    try:
        payload = json.loads(request.body)
    except (ValueError, UnicodeDecodeError):
        return JsonResponse({"error": "invalid"}, status=400)
    code, response = intake.receive(shop, ref, payload)
    return JsonResponse(response, status=code)


@require_GET
def detail(request, shop, ref):
    return JsonResponse(snapshot(get_object_or_404(Order, shop_id=shop, code=ref)))


@require_GET
def statement(request, shop, day):
    store = get_object_or_404(Shop, code=shop)
    try:
        day = date.fromisoformat(day)
    except ValueError:
        return HttpResponse(status=400)
    response = HttpResponse(
        statements.render(store, day), content_type="text/csv; charset=utf-8"
    )
    response["Content-Disposition"] = f'attachment; filename="{shop}-{day}.csv"'
    return response
