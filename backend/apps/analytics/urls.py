from django.urls import path

from .views import OverviewView, RecordViewView

urlpatterns = [
    path("videos/<str:slug>/view/", RecordViewView.as_view(), name="video-record-view"),
    path("analytics/overview/", OverviewView.as_view(), name="analytics-overview"),
]
