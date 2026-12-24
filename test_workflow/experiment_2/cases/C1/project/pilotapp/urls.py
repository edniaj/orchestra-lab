from django.urls import path

from . import views

urlpatterns = [
    path("ops/<slug:shop>/<slug:ref>/events/", views.events),
    path("ops/<slug:shop>/<slug:ref>/", views.detail),
    path("finance/<slug:shop>/<str:day>.csv", views.statement),
]
