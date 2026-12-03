from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from apps.videos.models import Video


def fake_video(name="test-video.mp4"):
    return SimpleUploadedFile(name, b"fake video content", content_type="video/mp4")


class VideoModelTests(TestCase):
    def test_video_creation(self):
        video = Video.objects.create(
            title="Test Video",
            description="Test description",
            video_file=fake_video(),
        )
        self.assertEqual(video.title, "Test Video")
        self.assertEqual(str(video), "Test Video")
        self.assertTrue(video.video_file.name.startswith("videos/"))
        self.assertEqual(video.source, Video.Source.UPLOAD)

    def test_slug_is_generated_and_unique(self):
        first = Video.objects.create(title="My Video", video_file=fake_video())
        second = Video.objects.create(title="My Video", video_file=fake_video("b.mp4"))
        self.assertEqual(first.slug, "my-video")
        self.assertEqual(second.slug, "my-video-2")

    def test_arabic_title_keeps_unicode_slug(self):
        video = Video.objects.create(title="مرحبا بالعالم", video_file=fake_video())
        self.assertEqual(video.slug, "مرحبا-بالعالم")

    def test_published_at_is_set_when_published(self):
        draft = Video.objects.create(title="Draft", video_file=fake_video())
        self.assertIsNone(draft.published_at)
        draft.is_published = True
        draft.save()
        self.assertIsNotNone(draft.published_at)

    def test_external_url_sets_source_and_embed(self):
        video = Video.objects.create(
            title="Linked", external_url="https://youtu.be/dQw4w9WgXcQ"
        )
        self.assertEqual(video.source, Video.Source.YOUTUBE)
        self.assertEqual(video.external_id, "dQw4w9WgXcQ")
        self.assertIn("youtube-nocookie.com/embed/dQw4w9WgXcQ", video.embed_url)
        self.assertIn("dQw4w9WgXcQ", video.default_thumbnail_url)

    def test_clean_requires_file_or_url(self):
        with self.assertRaises(ValidationError):
            Video(title="Nothing").full_clean()
