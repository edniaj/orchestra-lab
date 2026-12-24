from django.urls import path

from . import views

base = "stores/<int:store_id>/sales/<str:day>/"
urlpatterns = [
    path(base, views.summary, name="summary"),
    path(base + "detail/", views.detail, name="detail"),
    path(base + "report.csv", views.download, name="download"),
]
