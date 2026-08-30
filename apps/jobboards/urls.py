from django.urls import path

from . import api

app_name = "jobboards"

urlpatterns = [
    path("boards", api.boards_list, name="boards"),
    path("pages", api.pages_list, name="pages"),
    path("jobs/recent", api.recent_jobs, name="recent-jobs"),
]
