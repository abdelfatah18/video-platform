import shutil
import tempfile

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from apps.categories.models import Category
from apps.tags.models import Tag
from apps.videos.models import Video

TEMP_MEDIA = tempfile.mkdtemp()


@override_settings(MEDIA_ROOT=TEMP_MEDIA)
class VideoAPITests(APITestCase):
    url = "/api/v1/videos/"

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA, ignore_errors=True)

    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user("staff", password="Str0ng-Pass-9271", is_staff=True)
        self.viewer = User.objects.create_user("viewer", password="Str0ng-Pass-9271")

    def make(self, title, published=True, **extra):
        return Video.objects.create(
            title=title,
            external_url=extra.pop("external_url", "https://youtu.be/dQw4w9WgXcQ"),
            is_published=published,
            **extra,
        )

    def upload(self, **overrides):
        data = {
            "title": "My First Video",
            "description": "My first uploaded video",
            "video_file": SimpleUploadedFile("test-video.mp4", b"fake", content_type="video/mp4"),
        }
        data.update(overrides)
        return self.client.post(self.url, data, format="multipart")

    # --- writes require staff -------------------------------------------
    def test_anonymous_cannot_upload(self):
        self.assertEqual(self.upload().status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(Video.objects.count(), 0)

    def test_regular_user_cannot_upload(self):
        self.client.force_authenticate(self.viewer)
        self.assertEqual(self.upload().status_code, status.HTTP_403_FORBIDDEN)

    def test_staff_can_upload(self):
        self.client.force_authenticate(self.staff)
        response = self.upload()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        video = Video.objects.get()
        self.assertEqual(video.title, "My First Video")
        self.assertFalse(video.is_published)  # drafts by default

    def test_invalid_file_is_rejected(self):
        self.client.force_authenticate(self.staff)
        response = self.upload(
            video_file=SimpleUploadedFile("doc.pdf", b"x", content_type="application/pdf")
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Video.objects.count(), 0)

    def test_staff_can_add_linked_video_with_category_and_tags(self):
        Category.objects.create(name="Tech", slug="tech")
        Tag.objects.create(name="Django", slug="django")
        self.client.force_authenticate(self.staff)
        response = self.client.post(
            self.url,
            {
                "title": "Linked",
                "external_url": "https://youtu.be/dQw4w9WgXcQ",
                "category": "tech",
                "tags": ["django"],
                "is_published": True,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertEqual(response.data["source"], "youtube")
        self.assertEqual(response.data["category"], "tech")
        self.assertEqual(response.data["tags"], ["django"])
        self.assertIsNotNone(response.data["published_at"])

    # --- public reads ---------------------------------------------------
    def test_public_list_hides_drafts(self):
        self.make("Public")
        self.make("Draft", published=False, external_url="https://youtu.be/aaaaaaaaaaa")
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["title"], "Public")

    def test_staff_can_include_drafts(self):
        self.make("Draft", published=False)
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.get(self.url).data["count"], 0)
        self.assertEqual(self.client.get(self.url + "?include_drafts=1").data["count"], 1)

    def test_public_cannot_see_draft_detail(self):
        video = self.make("Draft", published=False)
        response = self.client.get(f"{self.url}{video.slug}/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_detail_by_slug(self):
        video = self.make("Hello World")
        response = self.client.get(f"{self.url}{video.slug}/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Hello World")
        self.assertIn("embed_url", response.data)
        self.assertEqual(response.data["like_count"], 0)

    def test_filters_and_search(self):
        tech = Category.objects.create(name="Tech", slug="tech")
        tag = Tag.objects.create(name="Django", slug="django")
        a = self.make("Django tutorial", category=tech, external_url="https://youtu.be/aaaaaaaaaaa")
        a.tags.add(tag)
        self.make("Cooking pasta", external_url="https://youtu.be/bbbbbbbbbbb")

        self.assertEqual(self.client.get(self.url + "?category=tech").data["count"], 1)
        self.assertEqual(self.client.get(self.url + "?tag=django").data["count"], 1)
        self.assertEqual(self.client.get(self.url + "?q=pasta").data["count"], 1)
        self.assertEqual(self.client.get(self.url + "?source=youtube").data["count"], 2)
        self.assertEqual(self.client.get(self.url + "?source=vimeo").data["count"], 0)

    def test_popular_ordering(self):
        self.make("Low", views=1, external_url="https://youtu.be/aaaaaaaaaaa")
        self.make("High", views=50, external_url="https://youtu.be/bbbbbbbbbbb")
        results = self.client.get(self.url + "?ordering=popular").data["results"]
        self.assertEqual(results[0]["title"], "High")

    def test_related_videos(self):
        tech = Category.objects.create(name="Tech", slug="tech")
        main = self.make("Main", category=tech, external_url="https://youtu.be/aaaaaaaaaaa")
        self.make("Same category", category=tech, external_url="https://youtu.be/bbbbbbbbbbb")
        self.make("Other", external_url="https://youtu.be/ccccccccccc")
        response = self.client.get(f"{self.url}{main.slug}/related/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([v["title"] for v in response.data], ["Same category"])

    # --- staff edit/delete ----------------------------------------------
    def test_staff_can_update_and_delete(self):
        video = self.make("Old title")
        self.client.force_authenticate(self.staff)
        response = self.client.patch(
            f"{self.url}{video.slug}/", {"title": "New title"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        video.refresh_from_db()
        self.assertEqual(video.title, "New title")
        self.assertEqual(self.client.delete(f"{self.url}{video.slug}/").status_code, 204)

    def test_regular_user_cannot_update(self):
        video = self.make("Title")
        self.client.force_authenticate(self.viewer)
        response = self.client.patch(f"{self.url}{video.slug}/", {"title": "X"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
