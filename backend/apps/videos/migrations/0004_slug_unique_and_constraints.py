from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):

    dependencies = [("videos", "0003_backfill_slugs_and_publish")]

    operations = [
        migrations.AlterField(
            model_name="video",
            name="slug",
            field=models.SlugField(allow_unicode=True, blank=True, max_length=220, unique=True),
        ),
        migrations.AddIndex(
            model_name="video",
            index=models.Index(fields=["is_published", "-published_at"], name="video_published_idx"),
        ),
        migrations.AddConstraint(
            model_name="video",
            constraint=models.UniqueConstraint(
                condition=~Q(external_id=""),
                fields=("social_account", "external_id"),
                name="uniq_video_account_external_id",
            ),
        ),
    ]
