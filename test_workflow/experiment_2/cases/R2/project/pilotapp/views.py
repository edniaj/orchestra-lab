import json
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_GET, require_POST

from . import commands, gateway, planner, syncfeed, wire
from .models import Room


def error(code, status=400):
    return JsonResponse({"error": code}, status=status)


@require_GET
def calendar(request):
    network, _ = gateway.caller(request)
    try:
        lower, upper = wire.interval(request.GET)
    except (KeyError, ValueError):
        return error("range")
    room = request.GET.get("room")
    if room is not None:
        get_object_or_404(Room, network=network, code=room)
    rows = planner.window(network, lower, upper, room)
    return JsonResponse({"revision": network.revision, "rows": rows})


@require_GET
def board(request, room, day):
    network, _ = gateway.caller(request)
    destination = get_object_or_404(Room, network=network, code=room)
    try:
        opening = datetime.combine(date.fromisoformat(day), time.min, ZoneInfo(destination.zone))
    except ValueError:
        return error("day")
    rows = planner.window(network, opening, opening + timedelta(days=1), room)
    return JsonResponse({
        "room": room,
        "day": day,
        "blocks": [wire.localized(row, destination) for row in rows],
    })


@require_POST
def edit(request, code):
    network, device = gateway.caller(request)
    try:
        body = json.loads(request.body)
    except (UnicodeError, ValueError):
        return error("command")
    try:
        return JsonResponse(commands.submit(network, device, code, body))
    except commands.Refused as exc:
        return error(exc.code, exc.status)


@require_GET
def sync(request, room):
    network, _ = gateway.caller(request)
    get_object_or_404(Room, network=network, code=room)
    try:
        lower, upper = wire.interval(request.GET)
    except (KeyError, ValueError):
        return error("range")
    try:
        page = syncfeed.page(network, room, lower, upper, request.GET)
    except (KeyError, ValueError):
        return error("cursor")
    return JsonResponse(page)
