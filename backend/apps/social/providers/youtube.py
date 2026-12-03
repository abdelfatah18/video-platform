from __future__ import annotations

import re
from datetime import timedelta
from typing import Iterator
from urllib.parse import urlencode

from django.conf import settings
from django.utils import timezone
from django.utils.dateparse import parse_datetime

from .base import (
    AccountInfo,
    BaseProvider,
    ProviderError,
    RemoteVideo,
    TokenData,
)

AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
API = "https://www.googleapis.com/youtube/v3"
SCOPE = "https://www.googleapis.com/auth/youtube.readonly"

_DURATION = re.compile(r"^P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$")


def parse_iso8601_duration(value: str) -> int:
    """'PT1H2M10S' -> 3730 seconds. Returns 0 when it cannot be parsed."""
    match = _DURATION.match(value or "")
    if not match:
        return 0
    days, hours, minutes, seconds = (int(part or 0) for part in match.groups())
    return days * 86400 + hours * 3600 + minutes * 60 + seconds


def _int(value) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _best_thumbnail(thumbnails: dict) -> str:
    for key in ("maxres", "standard", "high", "medium", "default"):
        if key in thumbnails and thumbnails[key].get("url"):
            return thumbnails[key]["url"]
    return ""


class YouTubeProvider(BaseProvider):
    platform = "youtube"
    label = "YouTube"

    def is_configured(self) -> bool:
        return bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET)

    def authorization_url(self, state: str, redirect_uri: str) -> str:
        params = {
            "client_id": settings.GOOGLE_CLIENT_ID,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": SCOPE,
            "access_type": "offline",
            "prompt": "consent",
            "state": state,
        }
        return f"{AUTH_URL}?{urlencode(params)}"

    def _token_from_response(self, data: dict, fallback_refresh: str = "") -> TokenData:
        if "access_token" not in data:
            raise ProviderError("Token response did not contain an access token.")
        expires_in = _int(data.get("expires_in"))
        return TokenData(
            access_token=data["access_token"],
            refresh_token=data.get("refresh_token", fallback_refresh),
            expires_at=timezone.now() + timedelta(seconds=expires_in)
            if expires_in
            else None,
            scope=data.get("scope", ""),
        )

    def exchange_code(self, code: str, redirect_uri: str) -> TokenData:
        data = self.http(
            "POST",
            TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": redirect_uri,
            },
        )
        return self._token_from_response(data)

    def refresh(self, refresh_token: str) -> TokenData:
        data = self.http(
            "POST",
            TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
            },
        )
        return self._token_from_response(data, fallback_refresh=refresh_token)

    def _get(self, path: str, access_token: str, params: dict) -> dict:
        return self.http(
            "GET",
            f"{API}/{path}",
            params=params,
            headers={"Authorization": f"Bearer {access_token}"},
        )

    def fetch_account(self, access_token: str) -> AccountInfo:
        data = self._get(
            "channels",
            access_token,
            {"part": "snippet,contentDetails", "mine": "true"},
        )
        items = data.get("items") or []
        if not items:
            raise ProviderError("No YouTube channel found for this Google account.")
        channel = items[0]
        snippet = channel.get("snippet", {})
        custom_url = snippet.get("customUrl", "")
        channel_id = channel["id"]
        profile_url = (
            f"https://www.youtube.com/{custom_url}"
            if custom_url.startswith("@")
            else f"https://www.youtube.com/channel/{channel_id}"
        )
        uploads = (
            channel.get("contentDetails", {})
            .get("relatedPlaylists", {})
            .get("uploads", "")
        )
        return AccountInfo(
            external_id=channel_id,
            display_name=snippet.get("title", "YouTube channel"),
            handle=custom_url,
            profile_url=profile_url,
            avatar_url=_best_thumbnail(snippet.get("thumbnails", {})),
            uploads_playlist_id=uploads,
        )

    def iter_videos(
        self, access_token: str, account_info: AccountInfo, limit: int
    ) -> Iterator[RemoteVideo]:
        playlist_id = account_info.uploads_playlist_id
        if not playlist_id:
            raise ProviderError("Channel has no uploads playlist.")

        yielded = 0
        page_token = ""
        while yielded < limit:
            params = {
                "part": "contentDetails",
                "playlistId": playlist_id,
                "maxResults": 50,
            }
            if page_token:
                params["pageToken"] = page_token
            page = self._get("playlistItems", access_token, params)
            ids = [
                item["contentDetails"]["videoId"]
                for item in page.get("items", [])
                if item.get("contentDetails", {}).get("videoId")
            ]
            if ids:
                details = self._get(
                    "videos",
                    access_token,
                    {
                        "part": "snippet,contentDetails,statistics,status",
                        "id": ",".join(ids),
                        "maxResults": 50,
                    },
                )
                for item in details.get("items", []):
                    if item.get("status", {}).get("privacyStatus") != "public":
                        continue
                    if yielded >= limit:
                        return
                    yielded += 1
                    yield self._to_remote_video(item)

            page_token = page.get("nextPageToken", "")
            if not page_token:
                return

    @staticmethod
    def _to_remote_video(item: dict) -> RemoteVideo:
        snippet = item.get("snippet", {})
        stats = item.get("statistics", {})
        published = snippet.get("publishedAt")
        return RemoteVideo(
            external_id=item["id"],
            title=snippet.get("title", ""),
            description=snippet.get("description", ""),
            url=f"https://www.youtube.com/watch?v={item['id']}",
            thumbnail_url=_best_thumbnail(snippet.get("thumbnails", {})),
            duration_seconds=parse_iso8601_duration(
                item.get("contentDetails", {}).get("duration", "")
            ),
            published_at=parse_datetime(published) if published else None,
            view_count=_int(stats.get("viewCount")),
            like_count=_int(stats.get("likeCount")),
            comment_count=_int(stats.get("commentCount")),
        )
