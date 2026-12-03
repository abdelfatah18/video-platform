from rest_framework import serializers

from apps.videos.serializers import VideoSerializer

from .models import Playlist


class PlaylistSerializer(serializers.ModelSerializer):
    video_count = serializers.SerializerMethodField()

    class Meta:
        model = Playlist
        fields = [
            "id", "name", "slug", "description", "thumbnail",
            "is_public", "video_count", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "slug", "created_at", "updated_at"]

    def get_video_count(self, obj):
        value = getattr(obj, "published_video_count", None)
        if value is not None:
            return value
        return obj.items.filter(video__is_published=True).count()

    def validate_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Playlist name is required.")
        return value


class PlaylistDetailSerializer(PlaylistSerializer):
    videos = serializers.SerializerMethodField()

    class Meta(PlaylistSerializer.Meta):
        fields = PlaylistSerializer.Meta.fields + ["videos"]

    def get_videos(self, obj):
        items = (
            obj.items.filter(video__is_published=True)
            .select_related("video", "video__category")
            .order_by("position", "id")
        )
        return VideoSerializer(
            [item.video for item in items], many=True, context=self.context
        ).data
