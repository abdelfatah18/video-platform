from django.shortcuts import get_object_or_404
from rest_framework import generics
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.core.pagination import StandardPagination
from apps.core.permissions import IsStaffOrReadOnly

from .selectors import annotate_engagement, filter_videos, visible_videos
from .serializers import VideoSerializer


def _include_drafts(request):
    return request.query_params.get("include_drafts", "").lower() in {"1", "true", "yes"}


class VideoListCreateView(generics.ListCreateAPIView):
    """GET: public catalogue with filters. POST: staff only (upload or link)."""

    serializer_class = VideoSerializer
    permission_classes = [IsStaffOrReadOnly]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    pagination_class = StandardPagination

    def get_queryset(self):
        user = self.request.user
        queryset = visible_videos(user, include_drafts=_include_drafts(self.request))
        queryset = annotate_engagement(queryset, user)
        return filter_videos(queryset, self.request.query_params)


class VideoDetailView(generics.RetrieveUpdateDestroyAPIView):
    serializer_class = VideoSerializer
    permission_classes = [IsStaffOrReadOnly]
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    lookup_field = "slug"
    lookup_url_kwarg = "slug"

    def get_queryset(self):
        user = self.request.user
        queryset = visible_videos(user, include_drafts=True)
        return annotate_engagement(queryset, user)


class RelatedVideosView(APIView):
    """Videos that share the category or a tag with the given video."""

    def get(self, request, slug):
        from django.db.models import Q

        base = visible_videos(request.user)
        video = get_object_or_404(base, slug=slug)

        related = Q(pk__in=[])
        if video.category_id:
            related |= Q(category_id=video.category_id)
        tag_ids = list(video.tags.values_list("id", flat=True))
        if tag_ids:
            related |= Q(tags__in=tag_ids)

        queryset = annotate_engagement(
            base.exclude(pk=video.pk).filter(related), request.user
        ).order_by("-views", "-id")[:8]
        serializer = VideoSerializer(queryset, many=True, context={"request": request})
        return Response(serializer.data)
