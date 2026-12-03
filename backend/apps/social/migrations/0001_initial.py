import apps.core.fields
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="SocialAccount",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("platform", models.CharField(choices=[("youtube", "YouTube"), ("facebook", "Facebook"), ("instagram", "Instagram"), ("tiktok", "TikTok"), ("vimeo", "Vimeo"), ("x", "X (Twitter)")], max_length=20)),
                ("external_id", models.CharField(blank=True, max_length=128)),
                ("display_name", models.CharField(max_length=200)),
                ("handle", models.CharField(blank=True, max_length=100)),
                ("profile_url", models.URLField(blank=True, max_length=500)),
                ("avatar_url", models.URLField(blank=True, max_length=700)),
                ("is_oauth_connected", models.BooleanField(default=False)),
                ("access_token", apps.core.fields.EncryptedTextField(blank=True)),
                ("refresh_token", apps.core.fields.EncryptedTextField(blank=True)),
                ("token_expires_at", models.DateTimeField(blank=True, null=True)),
                ("scopes", models.CharField(blank=True, max_length=500)),
                ("is_active", models.BooleanField(default=True)),
                ("auto_sync", models.BooleanField(default=True)),
                ("last_synced_at", models.DateTimeField(blank=True, null=True)),
                ("last_sync_status", models.CharField(choices=[("never", "Never synced"), ("ok", "OK"), ("error", "Error")], default="never", max_length=10)),
                ("last_sync_error", models.TextField(blank=True)),
                ("videos_synced_count", models.PositiveIntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("owner", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="social_accounts", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ["platform", "display_name"],
            },
        ),
        migrations.AddConstraint(
            model_name="socialaccount",
            constraint=models.UniqueConstraint(
                condition=models.Q(("external_id", ""), _negated=True),
                fields=("platform", "external_id"),
                name="uniq_social_platform_external_id",
            ),
        ),
    ]
