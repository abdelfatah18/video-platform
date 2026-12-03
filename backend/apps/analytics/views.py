import hashlib
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db.models import Count, F, Q, Sum
from django.db.models.functions import TruncDate
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.core.permissions import IsStaff
from apps.engagement.models import Comment, Favorite, Like
from apps.social.models import SocialAccount
from apps.videos.models import Video

from .models import ViewEvent


def viewer_hash(request) -> str:
    ip = request.META.get("REMOTE_ADDR", "")
    agent = request.META.get("HTTP_USER_AGENT", "")
    raw = f"{settings.SECRET_KEY}|{ip}|{agent}"
    return hashlib.sha256(raw.encode()).hexdigest()


class RecordViewView(APIView):
    """Called by the player when playback starts. Counts a viewer once per window."""

    permission_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "view"

    def post(self, request, slug):
        video = get_object_or_404(Video, slug=slug, is_published=True)
        fingerprint = viewer_hash(request)
        window_start = timezone.now() - timedelta(minutes=settings.VIEW_DEDUP_MINUTES)

        already_counted = ViewEvent.objects.filter(
            video=video, viewer_hash=fingerprint, created_at__gte=window_start
        ).exists()

        counted = not already_counted
        if counted:
            user = request.user if request.user.is_authenticated else None
            ViewEvent.objects.create(video=video, viewer_hash=fingerprint, user=user)
            Video.objects.filter(pk=video.pk).update(views=F("views") + 1)

        video.refresh_from_db(fields=["views"])
        return Response({"counted": counted, "views": video.views})


class OverviewView(APIView):
    """Dashboard numbers for the creator."""

    permission_classes = [IsStaff]

    def get(self, request):
        try:
            days = int(request.query_params.get("days", 30))
        except ValueError:
            days = 30
        days = max(1, min(days, 365))
        since = timezone.now() - timedelta(days=days)

        User = get_user_model()
        totals = {
            "videos": Video.objects.count(),
            "published_videos": Video.objects.filter(is_published=True).count(),
            "views": Video.objects.aggregate(total=Sum("views"))["total"] or 0,
            "likes": Like.objects.count(),
            "comments": Comment.objects.count(),
            "favorites": Favorite.objects.count(),
            "audience_members": User.objects.filter(is_staff=False).count(),
            "social_accounts": SocialAccount.objects.count(),
        }

        views_by_day = [
            {"date": row["day"], "views": row["total"]}
            for row in ViewEvent.objects.filter(created_at__gte=since)
            .annotate(day=TruncDate("created_at"))
            .values("day")
            .annotate(total=Count("id"))
            .order_by("day")
        ]

        top_videos = list(
            Video.objects.filter(is_published=True)
            .annotate(
                period_views=Count(
                    "view_events", filter=Q(view_events__created_at__gte=since)
                )
            )
            .order_by("-period_views", "-views", "-id")
            .values("id", "title", "slug", "views", "period_views")[:10]
        )

        return Response(
            {
                "days": days,
                "totals": totals,
                "views_by_day": views_by_day,
                "top_videos": top_videos,
            }
        )
