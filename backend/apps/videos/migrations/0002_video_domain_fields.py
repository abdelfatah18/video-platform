import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):
    """Evolve the MVP Video into the full content model (additive, keeps data)."""

    dependencies = [
        ("videos", "0001_initial"),
        ("categories", "0001_initial"),
        ("tags", "0001_initial"),
        ("social", "0001_initial"),
    ]

    operations = [
        migrations.RenameField(model_name="video", old_name="name", new_name="title"),
        migrations.AlterField(
            model_name="video",
            name="video_file",
            field=models.FileField(blank=True, upload_to="videos/"),
        ),
        # Nullable first so existing rows can be back-filled in migration 0003.
        migrations.AddField(
            model_name="video",
            name="slug",
            field=models.SlugField(allow_unicode=True, blank=True, max_length=220, null=True),
        ),
        migrations.AddField(
            model_name="video",
            name="source",
            field=models.CharField(choices=[("upload", "Uploaded file"), ("youtube", "YouTube"), ("vimeo", "Vimeo"), ("facebook", "Facebook"), ("instagram", "Instagram"), ("tiktok", "TikTok")], db_index=True, default="upload", max_length=20),
        ),
        migrations.AddField(model_name="video", name="external_url", field=models.URLField(blank=True, max_length=500)),
        migrations.AddField(model_name="video", name="external_id", field=models.CharField(blank=True, max_length=100)),
        migrations.AddField(model_name="video", name="embed_url", field=models.URLField(blank=True, max_length=700)),
        migrations.AddField(model_name="video", name="thumbnail", field=models.ImageField(blank=True, null=True, upload_to="thumbnails/")),
        migrations.AddField(model_name="video", name="thumbnail_url", field=models.URLField(blank=True, max_length=700)),
        migrations.AddField(model_name="video", name="duration", field=models.PositiveIntegerField(default=0, help_text="Seconds")),
        migrations.AddField(
            model_name="video",
            name="category",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="videos", to="categories.category"),
        ),
        migrations.AddField(
            model_name="video",
            name="tags",
            field=models.ManyToManyField(blank=True, related_name="videos", to="tags.tag"),
        ),
        migrations.AddField(
            model_name="video",
            name="social_account",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="videos", to="social.socialaccount"),
        ),
        migrations.AddField(model_name="video", name="views", field=models.PositiveBigIntegerField(default=0)),
        migrations.AddField(model_name="video", name="is_featured", field=models.BooleanField(default=False)),
        migrations.AddField(model_name="video", name="is_published", field=models.BooleanField(default=False)),
        migrations.AddField(model_name="video", name="published_at", field=models.DateTimeField(blank=True, db_index=True, null=True)),
        migrations.AddField(model_name="video", name="external_view_count", field=models.PositiveBigIntegerField(default=0)),
        migrations.AddField(model_name="video", name="external_like_count", field=models.PositiveBigIntegerField(default=0)),
        migrations.AddField(model_name="video", name="external_comment_count", field=models.PositiveBigIntegerField(default=0)),
        migrations.AddField(model_name="video", name="external_synced_at", field=models.DateTimeField(blank=True, null=True)),
        migrations.AddField(model_name="video", name="seo_title", field=models.CharField(blank=True, max_length=200)),
        migrations.AddField(model_name="video", name="seo_description", field=models.CharField(blank=True, max_length=320)),
    ]
