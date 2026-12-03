from rest_framework import serializers

from .models import Tag


class TagSerializer(serializers.ModelSerializer):
    class Meta:
        model = Tag

        fields = [
            "id",
            "name",
            "slug",
        ]

        read_only_fields = [
            "id",
        ]

    def validate_name(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Tag name is required."
            )

        return value

    def validate_slug(self, value):
        value = value.strip()

        if not value:
            raise serializers.ValidationError(
                "Tag slug is required."
            )

        return value