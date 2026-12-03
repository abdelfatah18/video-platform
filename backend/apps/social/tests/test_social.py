from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase, override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from apps.social import services
from apps.social.models import SocialAccount
from apps.social.providers.base import ProviderError
from apps.social.providers.youtube import parse_iso8601_duration
from apps.videos.models import Video

YT_SETTINGS = dict(
    GOOGLE_CLIENT_ID="client-id",
    GOOGLE_CLIENT_SECRET="client-secret",
    SOCIAL_OAUTH_REDIRECT_BASE="http://testserver",
    FRONTEND_URL="",
)


def fake_http(method, url, **kwargs):
    """Stand-in for the YouTube / Google endpoints."""
    if url.endswith("/token"):
        return {"access_token": "acc-1", "refresh_token": "ref-1", "expires_in": 3600, "scope": "yt"}
    if url.endswith("/channels"):
        return {
            "items": [
                {
                    "id": "UC123",
                    "snippet": {
                        "title": "My Channel",
                        "customUrl": "@mychannel",
                        "thumbnails": {"default": {"url": "https://img.example/a.jpg"}},
                    },
                    "contentDetails": {"relatedPlaylists": {"uploads": "UU123"}},
                }
            ]
        }
    if url.endswith("/playlistItems"):
        return {
            "items": [
                {"contentDetails": {"videoId": "aaaaaaaaaaa"}},
                {"contentDetails": {"videoId": "bbbbbbbbbbb"}},
            ]
        }
    if url.endswith("/videos"):
        def item(video_id, privacy, title):
            return {
                "id": video_id,
                "snippet": {
                    "title": title,
                    "description": "desc",
                    "publishedAt": "2026-01-02T03:04:05Z",
                    "thumbnails": {"high": {"url": "https://img.example/t.jpg"}},
                },
                "contentDetails": {"duration": "PT1M5S"},
                "statistics": {"viewCount": "100", "likeCount": "7", "commentCount": "3"},
                "status": {"privacyStatus": privacy},
            }
        return {"items": [item("aaaaaaaaaaa", "public", "First"), item("bbbbbbbbbbb", "private", "Secret")]}
    raise AssertionError(f"Unexpected URL {url}")


class DurationParsingTests(SimpleTestCase):
    def test_parse_iso8601_duration(self):
        self.assertEqual(parse_iso8601_duration("PT1H2M10S"), 3730)
        self.assertEqual(parse_iso8601_duration("PT45S"), 45)
        self.assertEqual(parse_iso8601_duration("PT5M"), 300)
        self.assertEqual(parse_iso8601_duration(""), 0)
        self.assertEqual(parse_iso8601_duration("garbage"), 0)


@override_settings(**YT_SETTINGS)
class SocialSyncTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_user(
            "staff", password="Str0ng-Pass-9271", is_staff=True
        )

    def connect(self):
        with patch("apps.social.providers.base.BaseProvider.http", side_effect=fake_http):
            return services.connect_account(self.staff, "youtube", "auth-code")

    def test_connect_creates_account_with_encrypted_tokens(self):
        account = self.connect()
        self.assertTrue(account.is_oauth_connected)
        self.assertEqual(account.external_id, "UC123")
        self.assertEqual(account.display_name, "My Channel")
        account.refresh_from_db()
        self.assertEqual(account.access_token, "acc-1")
        self.assertEqual(account.refresh_token, "ref-1")

        # The raw database value must not contain the plaintext token.
        from django.db import connection

        with connection.cursor() as cursor:
            cursor.execute("SELECT access_token FROM social_socialaccount WHERE id = %s", [account.pk])
            raw = cursor.fetchone()[0]
        self.assertNotIn("acc-1", raw)

    def test_connecting_twice_does_not_duplicate(self):
        self.connect()
        self.connect()
        self.assertEqual(SocialAccount.objects.count(), 1)

    def test_sync_imports_only_public_videos(self):
        account = self.connect()
        with patch("apps.social.providers.base.BaseProvider.http", side_effect=fake_http):
            result = services.sync_account(account)
        self.assertEqual((result.created, result.updated), (1, 0))
        video = Video.objects.get()
        self.assertEqual(video.title, "First")
        self.assertEqual(video.duration, 65)
        self.assertEqual(video.source, "youtube")
        self.assertEqual(video.external_view_count, 100)
        self.assertEqual(video.social_account, account)
        account.refresh_from_db()
        self.assertEqual(account.last_sync_status, SocialAccount.SyncStatus.OK)

    def test_resync_updates_stats_but_keeps_creator_edits(self):
        account = self.connect()
        with patch("apps.social.providers.base.BaseProvider.http", side_effect=fake_http):
            services.sync_account(account)
            video = Video.objects.get()
            video.title = "My better title"
            video.save()
            result = services.sync_account(account)
        self.assertEqual((result.created, result.updated), (0, 1))
        self.assertEqual(Video.objects.count(), 1)
        video.refresh_from_db()
        self.assertEqual(video.title, "My better title")

    @override_settings(SOCIAL_SYNC_AUTO_PUBLISH=False)
    def test_auto_publish_can_be_disabled(self):
        account = self.connect()
        with patch("apps.social.providers.base.BaseProvider.http", side_effect=fake_http):
            services.sync_account(account)
        self.assertFalse(Video.objects.get().is_published)

    def test_sync_adopts_manually_added_video(self):
        account = self.connect()
        manual = Video.objects.create(title="Manual", external_url="https://youtu.be/aaaaaaaaaaa")
        with patch("apps.social.providers.base.BaseProvider.http", side_effect=fake_http):
            result = services.sync_account(account)
        self.assertEqual((result.created, result.updated), (0, 1))
        manual.refresh_from_db()
        self.assertEqual(manual.social_account, account)

    def test_expired_token_is_refreshed(self):
        account = self.connect()
        account.token_expires_at = timezone.now() - timedelta(minutes=5)
        account.save()
        with patch("apps.social.providers.base.BaseProvider.http", side_effect=fake_http) as mocked:
            services.sync_account(account)
        token_calls = [c for c in mocked.call_args_list if c.args[1].endswith("/token")]
        self.assertEqual(len(token_calls), 1)
        self.assertEqual(token_calls[0].kwargs["data"]["grant_type"], "refresh_token")

    def test_provider_failure_is_recorded(self):
        account = self.connect()
        with patch(
            "apps.social.providers.base.BaseProvider.http",
            side_effect=ProviderError("quota exceeded"),
        ):
            with self.assertRaises(ProviderError):
                services.sync_account(account)
        account.refresh_from_db()
        self.assertEqual(account.last_sync_status, SocialAccount.SyncStatus.ERROR)
        self.assertIn("quota", account.last_sync_error)

    def test_manual_account_cannot_be_synced(self):
        manual = SocialAccount.objects.create(
            owner=self.staff, platform="facebook", display_name="Page",
            profile_url="https://facebook.com/page",
        )
        with self.assertRaises(ProviderError):
            services.sync_account(manual)

    def test_state_roundtrip_and_tampering(self):
        state = services.make_state(self.staff, "youtube")
        self.assertEqual(services.read_state(state, "youtube"), self.staff)
        with self.assertRaises(ProviderError):
            services.read_state(state + "x", "youtube")
        with self.assertRaises(ProviderError):
            services.read_state(state, "facebook")


@override_settings(**YT_SETTINGS)
class SocialAPITests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user("staff", password="Str0ng-Pass-9271", is_staff=True)
        self.viewer = User.objects.create_user("viewer", password="Str0ng-Pass-9271")

    def test_public_links_hide_secrets_and_inactive_accounts(self):
        SocialAccount.objects.create(
            owner=self.staff, platform="youtube", display_name="Chan",
            profile_url="https://youtube.com/@chan", access_token="secret",
        )
        SocialAccount.objects.create(
            owner=self.staff, platform="tiktok", display_name="Hidden",
            profile_url="https://tiktok.com/@h", is_active=False,
        )
        response = self.client.get("/api/v1/social/links/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertNotIn("access_token", response.data[0])
        self.assertNotIn("secret", str(response.data))

    def test_account_endpoints_require_staff(self):
        self.assertEqual(self.client.get("/api/v1/social/accounts/").status_code, 401)
        self.client.force_authenticate(self.viewer)
        self.assertEqual(self.client.get("/api/v1/social/accounts/").status_code, 403)

    def test_staff_can_add_manual_account_and_tokens_are_not_exposed(self):
        self.client.force_authenticate(self.staff)
        response = self.client.post(
            "/api/v1/social/accounts/",
            {"platform": "instagram", "display_name": "My IG", "profile_url": "https://instagram.com/me"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED, response.data)
        self.assertNotIn("access_token", response.data)
        self.assertFalse(response.data["is_oauth_connected"])

    def test_manual_account_requires_profile_url(self):
        self.client.force_authenticate(self.staff)
        response = self.client.post(
            "/api/v1/social/accounts/",
            {"platform": "instagram", "display_name": "My IG"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_connect_start_returns_authorization_url(self):
        self.client.force_authenticate(self.staff)
        response = self.client.post("/api/v1/social/connect/youtube/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        url = response.data["authorization_url"]
        self.assertTrue(url.startswith("https://accounts.google.com/"))
        self.assertIn("state=", url)
        self.assertIn("access_type=offline", url)

    @override_settings(GOOGLE_CLIENT_ID="", GOOGLE_CLIENT_SECRET="")
    def test_connect_start_fails_when_not_configured(self):
        self.client.force_authenticate(self.staff)
        response = self.client.post("/api/v1/social/connect/youtube/")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_connect_start_rejects_unsupported_platform(self):
        self.client.force_authenticate(self.staff)
        self.assertEqual(self.client.post("/api/v1/social/connect/tiktok/").status_code, 400)

    def test_callback_rejects_bad_state(self):
        response = self.client.get(
            "/api/v1/social/callback/youtube/", {"code": "abc", "state": "forged"}
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(SocialAccount.objects.count(), 0)

    def test_callback_connects_account(self):
        state = services.make_state(self.staff, "youtube")
        with patch("apps.social.providers.base.BaseProvider.http", side_effect=fake_http):
            response = self.client.get(
                "/api/v1/social/callback/youtube/", {"code": "abc", "state": state}
            )
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(SocialAccount.objects.get().external_id, "UC123")

    def test_sync_endpoint(self):
        state = services.make_state(self.staff, "youtube")
        with patch("apps.social.providers.base.BaseProvider.http", side_effect=fake_http):
            self.client.get("/api/v1/social/callback/youtube/", {"code": "abc", "state": state})
            account = SocialAccount.objects.get()
            self.client.force_authenticate(self.staff)
            response = self.client.post(f"/api/v1/social/accounts/{account.pk}/sync/")
        self.assertEqual(response.status_code, status.HTTP_200_OK, response.data)
        self.assertEqual(response.data["created"], 1)
