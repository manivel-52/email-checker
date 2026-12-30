from django.urls import path

from .views import (
    EmailListCreateView,
    EmailListDownloadView,
    EmailListProgressView,
    EmailListResultsView,
)

urlpatterns = [
    path("lists/", EmailListCreateView.as_view(), name="list-create"),
    path("lists/<int:pk>/progress/", EmailListProgressView.as_view(), name="list-progress"),
    path("lists/<int:pk>/results/", EmailListResultsView.as_view(), name="list-results"),
    path("lists/<int:pk>/download/", EmailListDownloadView.as_view(), name="list-download"),
]
