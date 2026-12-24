from django.urls import path

from . import views

urlpatterns = [
    path("cards/<str:ticker>/<str:fiscal>/<str:metric>/", views.card),
    path("archive/<slug:board>/<int:number>.csv", views.archive),
]
