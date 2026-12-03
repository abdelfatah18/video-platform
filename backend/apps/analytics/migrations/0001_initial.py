import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("videos", "0004_slug_unique_and_constraints"),
    ]

    operations = [
        migrations.CreateModel(
            name="ViewEvent",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("viewer_hash", models.CharField(max_length=64)),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("user", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="+", to=settings.AUTH_USER_MODEL)),
                ("video", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="view_events", to="videos.video")),
            ],
        ),
        migrations.AddIndex(
            model_name="viewevent",
            index=models.Index(fields=["video", "viewer_hash", "-created_at"], name="viewevent_dedup_idx"),
        ),
    ]
