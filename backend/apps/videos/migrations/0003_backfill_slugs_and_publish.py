from django.db import migrations
from django.utils.text import slugify


def backfill(apps, schema_editor):
    Video = apps.get_model("videos", "Video")
    used = set(
        Video.objects.exclude(slug__isnull=True)
        .exclude(slug="")
        .values_list("slug", flat=True)
    )
    for video in Video.objects.order_by("id"):
        # Videos uploaded with the MVP were visible immediately: keep them so.
        video.is_published = True
        video.published_at = video.created_at
        if not video.slug:
            base = slugify(video.title, allow_unicode=True)[:200] or "video"
            slug, counter = base, 2
            while slug in used:
                slug = f"{base}-{counter}"
                counter += 1
            used.add(slug)
            video.slug = slug
        video.save(update_fields=["slug", "is_published", "published_at"])


class Migration(migrations.Migration):

    dependencies = [("videos", "0002_video_domain_fields")]

    operations = [migrations.RunPython(backfill, migrations.RunPython.noop)]
