from django.urls import path

from . import api

app_name = "knowledge"

urlpatterns = [
    path("stats", api.stats, name="stats"),
]
