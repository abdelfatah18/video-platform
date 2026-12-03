from django.contrib import admin

from .models import Comment


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ["short_body", "user", "video", "is_visible", "created_at"]
    list_filter = ["is_visible"]
    search_fields = ["body", "user__username"]
    actions = ["hide", "show"]

    @admin.display(description="Comment")
    def short_body(self, obj):
        return obj.body[:60]

    @admin.action(description="Hide selected comments")
    def hide(self, request, queryset):
        queryset.update(is_visible=False)

    @admin.action(description="Show selected comments")
    def show(self, request, queryset):
        queryset.update(is_visible=True)
