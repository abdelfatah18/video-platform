from rest_framework import serializers

from apps.videos.serializers import VideoSerializer

from .models import Comment, Favorite, WatchProgress


class CommentSerializer(serializers.ModelSerializer):
    author = serializers.CharField(source="user.username", read_only=True)
    is_owner = serializers.SerializerMethodField()

    class Meta:
        model = Comment
        fields = ["id", "author", "body", "parent", "is_owner", "created_at"]
        read_only_fields = ["id", "created_at"]

    def get_is_owner(self, obj):
        request = self.context.get("request")
        return bool(request and request.user.is_authenticated and obj.user_id == request.user.id)

    def validate_body(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Comment cannot be empty.")
        if len(value) > 2000:
            raise serializers.ValidationError("Comment is too long (max 2000 characters).")
        return value

    def validate_parent(self, parent):
        video = self.context["video"]
        if parent is not None:
            if parent.video_id != video.id or not parent.is_visible:
                raise serializers.ValidationError("Invalid parent comment.")
            if parent.parent_id is not None:
                raise serializers.ValidationError("Replies can only be one level deep.")
        return parent


class ProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = WatchProgress
        fields = ["progress_seconds", "completed", "updated_at"]
        read_only_fields = ["updated_at"]


class HistoryItemSerializer(serializers.ModelSerializer):
    video = VideoSerializer(read_only=True)

    class Meta:
        model = WatchProgress
        fields = ["video", "progress_seconds", "completed", "updated_at"]


class FavoriteItemSerializer(serializers.ModelSerializer):
    video = VideoSerializer(read_only=True)

    class Meta:
        model = Favorite
        fields = ["video", "created_at"]
