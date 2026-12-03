from django.conf import settings
from django.db import models


class ViewEvent(models.Model):
    """One counted view. `viewer_hash` is a salted hash, never a raw IP."""

    video = models.ForeignKey("videos.Video", on_delete=models.CASCADE, related_name="view_events")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+"
    )
    viewer_hash = models.CharField(max_length=64)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        indexes = [
            models.Index(fields=["video", "viewer_hash", "-created_at"], name="viewevent_dedup_idx"),
        ]
