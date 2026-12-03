from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core.pagination import StandardPagination
from apps.videos.models import Video

from .models import Comment, Favorite, Like, WatchProgress
from .serializers import (
    CommentSerializer,
    FavoriteItemSerializer,
    HistoryItemSerializer,
    ProgressSerializer,
)


def get_published_video(slug):
    return get_object_or_404(Video, slug=slug, is_published=True)


class LikeView(APIView):
    permission_classes = [IsAuthenticated]

    def _payload(self, video, liked):
        return {"liked": liked, "like_count": video.likes.count()}

    def post(self, request, slug):
        video = get_published_video(slug)
        Like.objects.get_or_create(user=request.user, video=video)
        return Response(self._payload(video, True))

    def delete(self, request, slug):
        video = get_published_video(slug)
        Like.objects.filter(user=request.user, video=video).delete()
        return Response(self._payload(video, False))


class FavoriteView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, slug):
        video = get_published_video(slug)
        Favorite.objects.get_or_create(user=request.user, video=video)
        return Response({"favorited": True})

    def delete(self, request, slug):
        video = get_published_video(slug)
        Favorite.objects.filter(user=request.user, video=video).delete()
        return Response({"favorited": False})


class CommentListCreateView(generics.ListCreateAPIView):
    serializer_class = CommentSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]
    pagination_class = StandardPagination
    throttle_scope = "comment"

    def get_throttles(self):
        if self.request.method == "POST":
            return [ScopedRateThrottle()]
        return super().get_throttles()

    def get_video(self):
        return get_published_video(self.kwargs["slug"])

    def get_queryset(self):
        return (
            Comment.objects.filter(video=self.get_video(), is_visible=True)
            .select_related("user")
            .order_by("-created_at", "-id")
        )

    def get_serializer_context(self):
        context = super().get_serializer_context()
        context["video"] = self.get_video()
        return context

    def perform_create(self, serializer):
        serializer.save(user=self.request.user, video=self.get_video())


class CommentDeleteView(APIView):
    """Authors can delete their own comments; staff can delete any."""

    permission_classes = [IsAuthenticated]

    def delete(self, request, pk):
        comment = get_object_or_404(Comment, pk=pk)
        if comment.user_id != request.user.id and not request.user.is_staff:
            return Response(status=status.HTTP_403_FORBIDDEN)
        comment.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class ProgressView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, slug):
        video = get_published_video(slug)
        progress = WatchProgress.objects.filter(user=request.user, video=video).first()
        if progress is None:
            return Response({"progress_seconds": 0, "completed": False, "updated_at": None})
        return Response(ProgressSerializer(progress).data)

    def put(self, request, slug):
        video = get_published_video(slug)
        serializer = ProgressSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        progress, _ = WatchProgress.objects.update_or_create(
            user=request.user,
            video=video,
            defaults={
                "progress_seconds": serializer.validated_data.get("progress_seconds", 0),
                "completed": serializer.validated_data.get("completed", False),
            },
        )
        return Response(ProgressSerializer(progress).data)


class MyHistoryView(generics.ListAPIView):
    """'Continue watching': unfinished videos first-class citizens of the home page."""

    serializer_class = HistoryItemSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination

    def get_queryset(self):
        queryset = WatchProgress.objects.filter(
            user=self.request.user, video__is_published=True
        ).select_related("video", "video__category")
        if self.request.query_params.get("unfinished", "").lower() in {"1", "true", "yes"}:
            queryset = queryset.filter(completed=False)
        return queryset


class MyFavoritesView(generics.ListAPIView):
    serializer_class = FavoriteItemSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardPagination

    def get_queryset(self):
        return Favorite.objects.filter(
            user=self.request.user, video__is_published=True
        ).select_related("video", "video__category")
