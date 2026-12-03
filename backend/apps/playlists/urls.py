from django.urls import path

from .views import (
    PlaylistDetailView,
    PlaylistItemAddView,
    PlaylistItemRemoveView,
    PlaylistListCreateView,
    PlaylistReorderView,
)

urlpatterns = [
    path("playlists/", PlaylistListCreateView.as_view(), name="playlist-list-create"),
    path("playlists/<str:slug>/", PlaylistDetailView.as_view(), name="playlist-detail"),
    path("playlists/<str:slug>/items/", PlaylistItemAddView.as_view(), name="playlist-item-add"),
    path("playlists/<str:slug>/items/<str:video_slug>/", PlaylistItemRemoveView.as_view(), name="playlist-item-remove"),
    path("playlists/<str:slug>/order/", PlaylistReorderView.as_view(), name="playlist-reorder"),
]
