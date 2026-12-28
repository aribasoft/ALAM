from django.urls import path

from . import views

urlpatterns = [
    path("playbooks/", views.Books.as_view()),
    path("playbooks/sync/", views.Sync.as_view()),
    path("playbooks/<slug:slug>/", views.Book.as_view()),
    path("jobs/", views.Jobs.as_view()),
    path("jobs/<uuid:id>/", views.Job.as_view()),
    path("jobs/<uuid:id>/logs/", views.Logs.as_view()),
    path("jobs/<uuid:id>/cancel/", views.Cancel.as_view()),
]
