from django.urls import path

from . import views

urlpatterns = [
    path("farm/<slug:studio>/claim/", views.claim),
    path("farm/<slug:studio>/<slug:job>/<int:number>/pulse/", views.pulse),
    path("farm/<slug:studio>/<slug:job>/<int:number>/send/", views.send),
    path("desk/<slug:studio>/<slug:job>/<int:number>/review/", views.review),
    path("desk/<slug:studio>/sheet/", views.sheet),
]
