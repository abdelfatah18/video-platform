from django.urls import path

from .views import (
    CommentDeleteView,
    CommentListCreateView,
    FavoriteView,
    LikeView,
    MyFavoritesView,
    MyHistoryView,
    ProgressView,
)

urlpatterns = [
    path("videos/<str:slug>/like/", LikeView.as_view(), name="video-like"),
    path("videos/<str:slug>/favorite/", FavoriteView.as_view(), name="video-favorite"),
    path("videos/<str:slug>/comments/", CommentListCreateView.as_view(), name="video-comments"),
    path("videos/<str:slug>/progress/", ProgressView.as_view(), name="video-progress"),
    path("comments/<int:pk>/", CommentDeleteView.as_view(), name="comment-delete"),
    path("me/history/", MyHistoryView.as_view(), name="my-history"),
    path("me/favorites/", MyFavoritesView.as_view(), name="my-favorites"),
]
