from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase

from apps.videos.serializers import VideoSerializer


class VideoSerializerTests(TestCase):
    def test_valid_video_data(self):
        video_file = SimpleUploadedFile(
            "test-video.mp4",
            b"fake video content",
            content_type="video/mp4",
        )

        serializer = VideoSerializer(
            data={
                "title": "My Video",
                "description": "My description",
                "video_file": video_file,
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_title_is_required(self):
        video_file = SimpleUploadedFile(
            "test-video.mp4",
            b"fake video content",
            content_type="video/mp4",
        )

        serializer = VideoSerializer(
            data={
                "description": "My description",
                "video_file": video_file,
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("title", serializer.errors)

    def test_blank_title_is_rejected(self):
        video_file = SimpleUploadedFile(
            "test-video.mp4",
            b"fake video content",
            content_type="video/mp4",
        )

        serializer = VideoSerializer(
            data={
                "title": "   ",
                "description": "My description",
                "video_file": video_file,
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("title", serializer.errors)

    def test_invalid_extension_is_rejected(self):
        video_file = SimpleUploadedFile(
            "document.pdf",
            b"fake pdf content",
            content_type="application/pdf",
        )

        serializer = VideoSerializer(
            data={
                "title": "My Video",
                "description": "My description",
                "video_file": video_file,
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("video_file", serializer.errors)

    def test_file_over_500_mb_is_rejected(self):
        video_file = SimpleUploadedFile(
            "large-video.mp4",
            b"x" * (500 * 1024 * 1024 + 1),
            content_type="video/mp4",
        )

        serializer = VideoSerializer(
            data={
                "title": "Large Video",
                "description": "Large video",
                "video_file": video_file,
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("video_file", serializer.errors)

    def test_external_url_is_valid_without_file(self):
        serializer = VideoSerializer(
            data={"title": "Linked", "external_url": "https://youtu.be/dQw4w9WgXcQ"}
        )
        self.assertTrue(serializer.is_valid(), serializer.errors)

    def test_unsupported_external_url_is_rejected(self):
        serializer = VideoSerializer(
            data={"title": "Bad", "external_url": "https://example.com/video"}
        )
        self.assertFalse(serializer.is_valid())
        self.assertIn("external_url", serializer.errors)

    def test_file_or_url_is_required(self):
        serializer = VideoSerializer(data={"title": "Empty"})
        self.assertFalse(serializer.is_valid())

    def test_file_and_url_together_are_rejected(self):
        video_file = SimpleUploadedFile("a.mp4", b"x", content_type="video/mp4")
        serializer = VideoSerializer(
            data={
                "title": "Both",
                "video_file": video_file,
                "external_url": "https://youtu.be/dQw4w9WgXcQ",
            }
        )
        self.assertFalse(serializer.is_valid())
