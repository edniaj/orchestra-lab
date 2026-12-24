from django.urls import path

from . import views

urlpatterns = [
    path("exports/orders.csv", views.download),
    path("health/", views.health),
]
