from rest_framework import serializers

from .models import SocialAccount


class SocialAccountSerializer(serializers.ModelSerializer):
    """Staff view of an account. Tokens are never exposed."""

    platform_label = serializers.CharField(source="get_platform_display", read_only=True)

    class Meta:
        model = SocialAccount
        fields = [
            "id",
            "platform",
            "platform_label",
            "display_name",
            "handle",
            "profile_url",
            "avatar_url",
            "external_id",
            "is_oauth_connected",
            "is_active",
            "auto_sync",
            "last_synced_at",
            "last_sync_status",
            "last_sync_error",
            "videos_synced_count",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "external_id",
            "is_oauth_connected",
            "last_synced_at",
            "last_sync_status",
            "last_sync_error",
            "videos_synced_count",
            "created_at",
        ]

    def validate_display_name(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError("Display name is required.")
        return value

    def validate(self, attrs):
        profile_url = attrs.get(
            "profile_url", getattr(self.instance, "profile_url", "")
        )
        if not profile_url:
            raise serializers.ValidationError(
                {"profile_url": "Profile URL is required."}
            )
        return attrs


class PublicSocialLinkSerializer(serializers.ModelSerializer):
    platform_label = serializers.CharField(source="get_platform_display", read_only=True)

    class Meta:
        model = SocialAccount
        fields = ["platform", "platform_label", "display_name", "handle", "profile_url", "avatar_url"]
