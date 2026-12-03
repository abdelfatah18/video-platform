from django.contrib import admin

from .models import Video


@admin.register(Video)
class VideoAdmin(admin.ModelAdmin):
    list_display = [
        "title", "source", "category", "is_published", "is_featured",
        "views", "published_at",
    ]
    list_filter = ["is_published", "is_featured", "source", "category"]
    search_fields = ["title", "description", "external_id"]
    filter_horizontal = ["tags"]
    readonly_fields = [
        "views", "external_view_count", "external_like_count",
        "external_comment_count", "external_synced_at", "created_at", "updated_at",
    ]
    actions = ["publish", "unpublish"]

    @admin.action(description="Publish selected videos")
    def publish(self, request, queryset):
        for video in queryset:
            video.is_published = True
            video.save()

    @admin.action(description="Unpublish selected videos")
    def unpublish(self, request, queryset):
        queryset.update(is_published=False)
