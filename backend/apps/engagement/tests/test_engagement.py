from django.contrib.auth import get_user_model
from django.core.cache import cache
from rest_framework import status
from rest_framework.test import APITestCase

from apps.engagement.models import Comment
from apps.videos.models import Video


class EngagementAPITests(APITestCase):
    def setUp(self):
        cache.clear()
        User = get_user_model()
        self.user = User.objects.create_user("sara", password="Str0ng-Pass-9271")
        self.other = User.objects.create_user("omar", password="Str0ng-Pass-9271")
        self.staff = User.objects.create_user("staff", password="Str0ng-Pass-9271", is_staff=True)
        self.video = Video.objects.create(
            title="Watch me", external_url="https://youtu.be/dQw4w9WgXcQ", is_published=True
        )
        self.draft = Video.objects.create(
            title="Draft", external_url="https://youtu.be/aaaaaaaaaaa", is_published=False
        )
        self.base = f"/api/v1/videos/{self.video.slug}"

    # likes
    def test_like_requires_login(self):
        self.assertEqual(self.client.post(f"{self.base}/like/").status_code, 401)

    def test_like_and_unlike_are_idempotent(self):
        self.client.force_authenticate(self.user)
        first = self.client.post(f"{self.base}/like/")
        again = self.client.post(f"{self.base}/like/")
        self.assertEqual(first.data, {"liked": True, "like_count": 1})
        self.assertEqual(again.data["like_count"], 1)
        removed = self.client.delete(f"{self.base}/like/")
        self.assertEqual(removed.data, {"liked": False, "like_count": 0})

    def test_video_detail_reports_like_state_for_viewer(self):
        self.client.force_authenticate(self.user)
        self.client.post(f"{self.base}/like/")
        detail = self.client.get(f"{self.base}/")
        self.assertTrue(detail.data["is_liked"])
        self.assertEqual(detail.data["like_count"], 1)

    def test_cannot_like_draft(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(f"/api/v1/videos/{self.draft.slug}/like/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    # favorites
    def test_favorites_flow(self):
        self.client.force_authenticate(self.user)
        self.client.post(f"{self.base}/favorite/")
        listing = self.client.get("/api/v1/me/favorites/")
        self.assertEqual(listing.data["count"], 1)
        self.assertEqual(listing.data["results"][0]["video"]["slug"], self.video.slug)
        self.client.delete(f"{self.base}/favorite/")
        self.assertEqual(self.client.get("/api/v1/me/favorites/").data["count"], 0)

    # comments
    def test_comments_are_public_to_read_but_need_login_to_write(self):
        Comment.objects.create(user=self.user, video=self.video, body="Nice!")
        self.assertEqual(self.client.get(f"{self.base}/comments/").data["count"], 1)
        response = self.client.post(f"{self.base}/comments/", {"body": "hi"}, format="json")
        self.assertEqual(response.status_code, 401)

    def test_create_comment_and_reply(self):
        self.client.force_authenticate(self.user)
        top = self.client.post(f"{self.base}/comments/", {"body": "First"}, format="json")
        self.assertEqual(top.status_code, status.HTTP_201_CREATED, top.data)
        self.assertEqual(top.data["author"], "sara")
        reply = self.client.post(
            f"{self.base}/comments/", {"body": "Reply", "parent": top.data["id"]}, format="json"
        )
        self.assertEqual(reply.status_code, status.HTTP_201_CREATED, reply.data)
        nested = self.client.post(
            f"{self.base}/comments/", {"body": "Too deep", "parent": reply.data["id"]}, format="json"
        )
        self.assertEqual(nested.status_code, status.HTTP_400_BAD_REQUEST)

    def test_blank_comment_rejected(self):
        self.client.force_authenticate(self.user)
        response = self.client.post(f"{self.base}/comments/", {"body": "   "}, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_hidden_comments_are_not_listed(self):
        Comment.objects.create(user=self.user, video=self.video, body="ok")
        Comment.objects.create(user=self.user, video=self.video, body="spam", is_visible=False)
        self.assertEqual(self.client.get(f"{self.base}/comments/").data["count"], 1)

    def test_only_author_or_staff_can_delete_comment(self):
        comment = Comment.objects.create(user=self.user, video=self.video, body="mine")
        self.client.force_authenticate(self.other)
        self.assertEqual(self.client.delete(f"/api/v1/comments/{comment.pk}/").status_code, 403)
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.delete(f"/api/v1/comments/{comment.pk}/").status_code, 204)
        other_comment = Comment.objects.create(user=self.user, video=self.video, body="again")
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.delete(f"/api/v1/comments/{other_comment.pk}/").status_code, 204)

    # watch progress
    def test_progress_save_and_continue_watching(self):
        self.client.force_authenticate(self.user)
        self.assertEqual(self.client.get(f"{self.base}/progress/").data["progress_seconds"], 0)
        saved = self.client.put(
            f"{self.base}/progress/", {"progress_seconds": 42}, format="json"
        )
        self.assertEqual(saved.status_code, status.HTTP_200_OK, saved.data)
        self.assertEqual(self.client.get(f"{self.base}/progress/").data["progress_seconds"], 42)
        history = self.client.get("/api/v1/me/history/?unfinished=1")
        self.assertEqual(history.data["count"], 1)
        self.assertEqual(history.data["results"][0]["progress_seconds"], 42)
        self.client.put(
            f"{self.base}/progress/", {"progress_seconds": 99, "completed": True}, format="json"
        )
        self.assertEqual(self.client.get("/api/v1/me/history/?unfinished=1").data["count"], 0)

    def test_progress_requires_login(self):
        self.assertEqual(self.client.put(f"{self.base}/progress/", {"progress_seconds": 1}).status_code, 401)
