from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from apps.playlists.models import Playlist
from apps.videos.models import Video


class PlaylistAPITests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user("staff", password="Str0ng-Pass-9271", is_staff=True)
        self.viewer = User.objects.create_user("viewer", password="Str0ng-Pass-9271")
        self.v1 = Video.objects.create(title="One", external_url="https://youtu.be/aaaaaaaaaaa", is_published=True)
        self.v2 = Video.objects.create(title="Two", external_url="https://youtu.be/bbbbbbbbbbb", is_published=True)
        self.draft = Video.objects.create(title="Draft", external_url="https://youtu.be/ccccccccccc")

    def test_slug_is_generated(self):
        playlist = Playlist.objects.create(name="Beginner Series")
        self.assertEqual(playlist.slug, "beginner-series")

    def test_only_staff_can_create(self):
        payload = {"name": "Series"}
        self.assertEqual(self.client.post("/api/v1/playlists/", payload, format="json").status_code, 401)
        self.client.force_authenticate(self.viewer)
        self.assertEqual(self.client.post("/api/v1/playlists/", payload, format="json").status_code, 403)
        self.client.force_authenticate(self.staff)
        response = self.client.post("/api/v1/playlists/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)

    def test_private_playlists_hidden_from_public(self):
        Playlist.objects.create(name="Public")
        Playlist.objects.create(name="Private", is_public=False)
        response = self.client.get("/api/v1/playlists/")
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(self.client.get("/api/v1/playlists/private/").status_code, 404)

    def test_add_order_and_remove_items(self):
        playlist = Playlist.objects.create(name="Series")
        self.client.force_authenticate(self.staff)
        base = f"/api/v1/playlists/{playlist.slug}"
        self.assertEqual(self.client.post(f"{base}/items/", {"video": self.v1.slug}, format="json").status_code, 201)
        self.assertEqual(self.client.post(f"{base}/items/", {"video": self.v2.slug}, format="json").status_code, 201)
        # adding again is idempotent
        self.assertEqual(self.client.post(f"{base}/items/", {"video": self.v2.slug}, format="json").status_code, 200)
        self.client.post(f"{base}/items/", {"video": self.draft.slug}, format="json")

        self.client.force_authenticate(None)
        detail = self.client.get(f"{base}/")
        self.assertEqual([v["slug"] for v in detail.data["videos"]], [self.v1.slug, self.v2.slug])
        self.assertEqual(detail.data["video_count"], 2)  # drafts are not counted/shown

        self.client.force_authenticate(self.staff)
        reorder = self.client.put(
            f"{base}/order/",
            {"videos": [self.draft.slug, self.v2.slug, self.v1.slug]},
            format="json",
        )
        self.assertEqual(reorder.status_code, status.HTTP_200_OK, reorder.data)
        self.client.force_authenticate(None)
        order = [v["slug"] for v in self.client.get(f"{base}/").data["videos"]]
        self.assertEqual(order, [self.v2.slug, self.v1.slug])

        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.delete(f"{base}/items/{self.v1.slug}/").status_code, 204)

    def test_reorder_requires_complete_list(self):
        playlist = Playlist.objects.create(name="Series")
        self.client.force_authenticate(self.staff)
        base = f"/api/v1/playlists/{playlist.slug}"
        self.client.post(f"{base}/items/", {"video": self.v1.slug}, format="json")
        response = self.client.put(f"{base}/order/", {"videos": []}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
