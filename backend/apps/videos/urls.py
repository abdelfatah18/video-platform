from django.urls import path

from .views import RelatedVideosView, VideoDetailView, VideoListCreateView

urlpatterns = [
    path("videos/", VideoListCreateView.as_view(), name="video-list-create"),
    path("videos/<str:slug>/", VideoDetailView.as_view(), name="video-detail"),
    path("videos/<str:slug>/related/", RelatedVideosView.as_view(), name="video-related"),
]
