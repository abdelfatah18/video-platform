from django.db import transaction
from django.db.models import Count, Max, Q
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.pagination import StandardPagination
from apps.core.permissions import IsStaff, IsStaffOrReadOnly
from apps.videos.models import Video

from .models import Playlist, PlaylistItem
from .serializers import PlaylistDetailSerializer, PlaylistSerializer


def playlists_for(user):
    queryset = Playlist.objects.annotate(
        published_video_count=Count(
            "items", filter=Q(items__video__is_published=True), distinct=True
        )
    )
    if user and user.is_authenticated and user.is_staff:
        return queryset
    return queryset.filter(is_public=True)


class PlaylistListCreateView(generics.ListCreateAPIView):
    serializer_class = PlaylistSerializer
    permission_classes = [IsStaffOrReadOnly]
    pagination_class = StandardPagination

    def get_queryset(self):
        return playlists_for(self.request.user).order_by("name")


class PlaylistDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsStaffOrReadOnly]
    lookup_field = "slug"
    lookup_url_kwarg = "slug"

    def get_serializer_class(self):
        if self.request.method == "GET":
            return PlaylistDetailSerializer
        return PlaylistSerializer

    def get_queryset(self):
        return playlists_for(self.request.user)


class PlaylistItemAddView(APIView):
    """Staff: add a video (by slug) to the end of a playlist."""

    permission_classes = [IsStaff]

    def post(self, request, slug):
        playlist = get_object_or_404(Playlist, slug=slug)
        video = get_object_or_404(Video, slug=request.data.get("video", ""))
        with transaction.atomic():
            last = playlist.items.aggregate(m=Max("position"))["m"]
            item, created = PlaylistItem.objects.get_or_create(
                playlist=playlist,
                video=video,
                defaults={"position": 0 if last is None else last + 1},
            )
        return Response(
            {"video": video.slug, "position": item.position},
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class PlaylistItemRemoveView(APIView):
    permission_classes = [IsStaff]

    def delete(self, request, slug, video_slug):
        item = get_object_or_404(PlaylistItem, playlist__slug=slug, video__slug=video_slug)
        item.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)


class PlaylistReorderView(APIView):
    """Staff: PUT {"videos": ["slug-a", "slug-b", ...]} sets the order."""

    permission_classes = [IsStaff]

    def put(self, request, slug):
        playlist = get_object_or_404(Playlist, slug=slug)
        slugs = request.data.get("videos")
        if not isinstance(slugs, list):
            return Response(
                {"videos": "Expected a list of video slugs."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        items = {i.video.slug: i for i in playlist.items.select_related("video")}
        if set(slugs) != set(items) or len(slugs) != len(items):
            return Response(
                {"videos": "The list must contain every video of the playlist exactly once."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        with transaction.atomic():
            for position, video_slug in enumerate(slugs):
                PlaylistItem.objects.filter(pk=items[video_slug].pk).update(position=position)
        return Response({"videos": slugs})
