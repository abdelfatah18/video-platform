from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from apps.analytics.models import ViewEvent
from apps.videos.models import Video


class AnalyticsAPITests(APITestCase):
    def setUp(self):
        cache.clear()
        User = get_user_model()
        self.staff = User.objects.create_user("staff", password="Str0ng-Pass-9271", is_staff=True)
        self.viewer = User.objects.create_user("viewer", password="Str0ng-Pass-9271")
        self.video = Video.objects.create(
            title="Clip", external_url="https://youtu.be/dQw4w9WgXcQ", is_published=True
        )
        self.url = f"/api/v1/videos/{self.video.slug}/view/"

    def test_view_is_counted_once_per_window(self):
        first = self.client.post(self.url, HTTP_USER_AGENT="browser-a")
        self.assertEqual(first.status_code, status.HTTP_200_OK)
        self.assertEqual(first.data, {"counted": True, "views": 1})
        repeat = self.client.post(self.url, HTTP_USER_AGENT="browser-a")
        self.assertEqual(repeat.data, {"counted": False, "views": 1})
        self.assertEqual(ViewEvent.objects.count(), 1)

    def test_different_viewers_are_counted_separately(self):
        self.client.post(self.url, HTTP_USER_AGENT="browser-a")
        second = self.client.post(self.url, HTTP_USER_AGENT="browser-b")
        self.assertEqual(second.data["views"], 2)

    def test_draft_video_cannot_be_viewed(self):
        draft = Video.objects.create(title="Draft", external_url="https://youtu.be/aaaaaaaaaaa")
        response = self.client.post(f"/api/v1/videos/{draft.slug}/view/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_overview_requires_staff(self):
        url = "/api/v1/analytics/overview/"
        self.assertEqual(self.client.get(url).status_code, 401)
        self.client.force_authenticate(self.viewer)
        self.assertEqual(self.client.get(url).status_code, 403)

    def test_overview_numbers(self):
        self.client.post(self.url, HTTP_USER_AGENT="browser-a")
        self.client.force_authenticate(self.staff)
        response = self.client.get("/api/v1/analytics/overview/?days=7")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["days"], 7)
        self.assertEqual(response.data["totals"]["videos"], 1)
        self.assertEqual(response.data["totals"]["views"], 1)
        self.assertEqual(response.data["totals"]["audience_members"], 1)
        self.assertEqual(len(response.data["views_by_day"]), 1)
        self.assertEqual(response.data["top_videos"][0]["period_views"], 1)

    def test_overview_clamps_days(self):
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.get("/api/v1/analytics/overview/?days=9999").data["days"], 365)
        self.assertEqual(self.client.get("/api/v1/analytics/overview/?days=abc").data["days"], 30)
