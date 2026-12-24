"""The proxy stamps each worker and reviewer request."""
import json
from functools import wraps

from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET, require_POST

from . import dispatch, readings, receipts, sheets
from .errors import Invalid, Refused
from .models import Studio


def station(function):
    @wraps(function)
    def respond(request, studio, **route):
        farm = get_object_or_404(Studio, slug=studio)
        try:
            at = int(request.headers["X-Tick"])
            if at < 0:
                raise ValueError
            data = json.loads(request.body) if request.method == "POST" else {}
            if not isinstance(data, dict):
                raise Invalid
            return JsonResponse(function(request, farm, at, data, **route))
        except (Invalid, KeyError, ValueError):
            return JsonResponse({"error": "invalid"}, status=400)
        except Refused:
            return JsonResponse({"error": "refused"}, status=409)
    return respond


def worker(request):
    return request.headers["X-Machine"], request.headers["X-Boot"]


@require_POST
@station
def claim(request, studio, at, data):
    return {"assignment": dispatch.claim(studio, *worker(request), at, data["lanes"])}


@require_POST
@station
def pulse(request, studio, at, data, job, number):
    return {"expires": dispatch.pulse(studio, *worker(request), at, job, number)}


@require_POST
@station
def send(request, studio, at, data, job, number):
    return {"result": receipts.send(studio, *worker(request), at, job, number, data)}


@require_POST
@station
def review(request, studio, at, data, job, number):
    return {"result": readings.record(studio, job, number, request.headers["X-Reader"], at, data["vote"])}


@require_GET
@station
def sheet(request, studio, at, data):
    return sheets.download(studio, at)
