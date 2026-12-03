from django.contrib import admin

from .models import SocialAccount


@admin.register(SocialAccount)
class SocialAccountAdmin(admin.ModelAdmin):
    list_display = [
        "display_name", "platform", "is_oauth_connected", "is_active",
        "last_sync_status", "last_synced_at", "videos_synced_count",
    ]
    list_filter = ["platform", "is_oauth_connected", "is_active", "last_sync_status"]
    search_fields = ["display_name", "handle", "external_id"]
    # Tokens are deliberately not shown or editable in the admin.
    exclude = ["access_token", "refresh_token"]
    readonly_fields = [
        "external_id", "token_expires_at", "scopes", "last_synced_at",
        "last_sync_status", "last_sync_error", "videos_synced_count",
        "created_at", "updated_at",
    ]
