from django.urls import path

from . import views

urlpatterns = [
    path("ops/calendar/", views.calendar, name="calendar"),
    path("boards/<slug:room>/<slug:day>/", views.board, name="board"),
    path("ops/<slug:code>/edit/", views.edit, name="edit"),
    path("boards/<slug:room>/", views.sync, name="sync"),
]
