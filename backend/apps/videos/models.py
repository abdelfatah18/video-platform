from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.core.slugs import unique_slugify

from .embeds import parse_external_url


class Video(models.Model):
    """A video shown on the public site.

    It is either an uploaded file (`source="upload"`) or a link to a video that
    lives on a social platform (`source` = youtube / vimeo / facebook / ...).
    Linked videos are played through the platform's own embed player.
    """

    class Source(models.TextChoices):
        UPLOAD = "upload", "Uploaded file"
        YOUTUBE = "youtube", "YouTube"
        VIMEO = "vimeo", "Vimeo"
        FACEBOOK = "facebook", "Facebook"
        INSTAGRAM = "instagram", "Instagram"
        TIKTOK = "tiktok", "TikTok"

    title = models.CharField(max_length=200)
    slug = models.SlugField(
        max_length=220, unique=True, allow_unicode=True, blank=True
    )
    description = models.TextField(blank=True)

    source = models.CharField(
        max_length=20, choices=Source.choices, default=Source.UPLOAD, db_index=True
    )
    video_file = models.FileField(upload_to="videos/", blank=True)
    external_url = models.URLField(max_length=500, blank=True)
    external_id = models.CharField(max_length=100, blank=True)
    embed_url = models.URLField(max_length=700, blank=True)

    thumbnail = models.ImageField(upload_to="thumbnails/", blank=True, null=True)
    thumbnail_url = models.URLField(max_length=700, blank=True)
    duration = models.PositiveIntegerField(default=0, help_text="Seconds")

    category = models.ForeignKey(
        "categories.Category",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="videos",
    )
    tags = models.ManyToManyField("tags.Tag", blank=True, related_name="videos")
    social_account = models.ForeignKey(
        "social.SocialAccount",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="videos",
    )

    views = models.PositiveBigIntegerField(default=0)
    is_featured = models.BooleanField(default=False)
    is_published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True, db_index=True)

    # Statistics reported by the source platform (kept apart from our own views).
    external_view_count = models.PositiveBigIntegerField(default=0)
    external_like_count = models.PositiveBigIntegerField(default=0)
    external_comment_count = models.PositiveBigIntegerField(default=0)
    external_synced_at = models.DateTimeField(null=True, blank=True)

    seo_title = models.CharField(max_length=200, blank=True)
    seo_description = models.CharField(max_length=320, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["is_published", "-published_at"], name="video_published_idx"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["social_account", "external_id"],
                condition=~Q(external_id=""),
                name="uniq_video_account_external_id",
            )
        ]

    def __str__(self):
        return self.title

    def clean(self):
        if not self.video_file and not self.external_url:
            raise ValidationError(
                "Provide either an uploaded video file or an external video URL."
            )
        if self.external_url and parse_external_url(self.external_url) is None:
            raise ValidationError({"external_url": "Unsupported video URL."})

    def save(self, *args, **kwargs):
        if self.external_url:
            info = parse_external_url(self.external_url)
            if info:
                self.source = info.platform
                self.external_id = info.external_id
                self.embed_url = info.embed_url
        if not self.slug:
            self.slug = unique_slugify(self, self.title)
        if self.is_published and not self.published_at:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    @property
    def default_thumbnail_url(self):
        if self.thumbnail_url:
            return self.thumbnail_url
        if self.source == self.Source.YOUTUBE and self.external_id:
            return f"https://i.ytimg.com/vi/{self.external_id}/hqdefault.jpg"
        return ""
