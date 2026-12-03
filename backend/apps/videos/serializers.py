from pathlib import Path

from rest_framework import serializers

from apps.categories.models import Category
from apps.tags.models import Tag

from .embeds import SUPPORTED_PLATFORMS, parse_external_url
from .models import Video


class VideoSerializer(serializers.ModelSerializer):
    MAX_VIDEO_SIZE = 500 * 1024 * 1024
    ALLOWED_EXTENSIONS = {".mp4", ".webm", ".mov"}
    MAX_THUMBNAIL_SIZE = 5 * 1024 * 1024
    ALLOWED_THUMBNAIL_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

    category = serializers.SlugRelatedField(
        slug_field="slug",
        queryset=Category.objects.filter(is_active=True),
        required=False,
        allow_null=True,
    )
    tags = serializers.SlugRelatedField(
        slug_field="slug",
        many=True,
        queryset=Tag.objects.all(),
        required=False,
    )
    thumbnail_display = serializers.SerializerMethodField()
    like_count = serializers.SerializerMethodField()
    comment_count = serializers.SerializerMethodField()
    is_liked = serializers.SerializerMethodField()
    is_favorited = serializers.SerializerMethodField()
    creator_platform = serializers.SerializerMethodField()

    class Meta:
        model = Video
        fields = [
            "id",
            "title",
            "slug",
            "description",
            "source",
            "video_file",
            "external_url",
            "embed_url",
            "thumbnail",
            "thumbnail_display",
            "duration",
            "category",
            "tags",
            "views",
            "like_count",
            "comment_count",
            "is_liked",
            "is_favorited",
            "is_featured",
            "is_published",
            "published_at",
            "external_view_count",
            "creator_platform",
            "seo_title",
            "seo_description",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "slug",
            "source",
            "embed_url",
            "views",
            "published_at",
            "external_view_count",
            "created_at",
            "updated_at",
        ]

    # --- computed fields -------------------------------------------------
    def get_thumbnail_display(self, obj):
        if obj.thumbnail:
            request = self.context.get("request")
            url = obj.thumbnail.url
            return request.build_absolute_uri(url) if request else url
        return obj.default_thumbnail_url or None

    def get_like_count(self, obj):
        value = getattr(obj, "like_count", None)
        return value if value is not None else obj.likes.count()

    def get_comment_count(self, obj):
        value = getattr(obj, "comment_count", None)
        if value is not None:
            return value
        return obj.comments.filter(is_visible=True).count()

    def get_is_liked(self, obj):
        return bool(getattr(obj, "user_liked", False))

    def get_is_favorited(self, obj):
        return bool(getattr(obj, "user_favorited", False))

    def get_creator_platform(self, obj):
        return obj.source if obj.source != Video.Source.UPLOAD else None

    # --- validation ------------------------------------------------------
    def validate_title(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Video title is required.")
        return value

    def validate_video_file(self, value):
        if value.size > self.MAX_VIDEO_SIZE:
            raise serializers.ValidationError("Video file size must not exceed 500 MB.")
        extension = Path(value.name).suffix.lower()
        if extension not in self.ALLOWED_EXTENSIONS:
            raise serializers.ValidationError(
                "Unsupported video format. Allowed formats: MP4, WebM, MOV."
            )
        return value

    def validate_thumbnail(self, value):
        if value is None:
            return value
        if value.size > self.MAX_THUMBNAIL_SIZE:
            raise serializers.ValidationError("Thumbnail must not exceed 5 MB.")
        extension = Path(value.name).suffix.lower()
        if extension not in self.ALLOWED_THUMBNAIL_EXTENSIONS:
            raise serializers.ValidationError(
                "Unsupported image format. Allowed: JPG, PNG, WebP."
            )
        return value

    def validate_external_url(self, value):
        value = value.strip()
        if value and parse_external_url(value) is None:
            raise serializers.ValidationError(
                "Unsupported or invalid video URL. Supported platforms: "
                + ", ".join(SUPPORTED_PLATFORMS)
                + "."
            )
        return value

    def validate(self, attrs):
        instance = self.instance
        video_file = attrs.get("video_file", getattr(instance, "video_file", None))
        external_url = attrs.get("external_url", getattr(instance, "external_url", ""))

        if not video_file and not external_url:
            raise serializers.ValidationError(
                {"video_file": "Upload a video file or provide an external_url."}
            )
        if video_file and external_url:
            raise serializers.ValidationError(
                {"external_url": "Provide either video_file or external_url, not both."}
            )
        return attrs
