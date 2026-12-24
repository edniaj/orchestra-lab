from django.http import Http404, HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET

from .exports import render
from .models import Edition
from .outcomes import comparison


@require_GET
def card(request, ticker, fiscal, metric):
    key = "/".join((ticker, fiscal, metric))
    try:
        result = comparison(key, request.GET.get("at"))
    except ValueError as exc:
        raise Http404 from exc
    return JsonResponse(result)


@require_GET
def archive(request, board, number):
    saved = get_object_or_404(Edition, board=board, number=number)
    return HttpResponse(
        render(saved.manifest),
        content_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{board}-{number}.csv"'},
    )
