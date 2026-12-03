from django.db.models import Count, Exists, OuterRef, Q

from apps.engagement.models import Favorite, Like

from .models import Video

ORDERINGS = {
    "latest": ("-published_at", "-id"),
    "oldest": ("published_at", "id"),
    "popular": ("-views", "-id"),
    "title": ("title", "id"),
}


def visible_videos(user, include_drafts=False):
    """Published videos for everyone; staff may also see drafts."""
    queryset = Video.objects.select_related("category", "social_account").prefetch_related("tags")
    is_staff = bool(user and user.is_authenticated and user.is_staff)
    if is_staff and include_drafts:
        return queryset
    return queryset.filter(is_published=True)


def annotate_engagement(queryset, user=None):
    queryset = queryset.annotate(
        like_count=Count("likes", distinct=True),
        comment_count=Count(
            "comments", filter=Q(comments__is_visible=True), distinct=True
        ),
    )
    if user and user.is_authenticated:
        queryset = queryset.annotate(
            user_liked=Exists(Like.objects.filter(video=OuterRef("pk"), user=user)),
            user_favorited=Exists(
                Favorite.objects.filter(video=OuterRef("pk"), user=user)
            ),
        )
    return queryset


def filter_videos(queryset, params):
    category = params.get("category")
    if category:
        queryset = queryset.filter(category__slug=category)

    tag = params.get("tag")
    if tag:
        queryset = queryset.filter(tags__slug=tag)

    source = params.get("source")
    if source in Video.Source.values:
        queryset = queryset.filter(source=source)

    if params.get("featured", "").lower() in {"1", "true", "yes"}:
        queryset = queryset.filter(is_featured=True)

    search = (params.get("q") or "").strip()
    if search:
        queryset = queryset.filter(
            Q(title__icontains=search)
            | Q(description__icontains=search)
            | Q(tags__name__icontains=search)
            | Q(category__name__icontains=search)
        )

    ordering = ORDERINGS.get(params.get("ordering", ""), ORDERINGS["latest"])
    return queryset.order_by(*ordering)
