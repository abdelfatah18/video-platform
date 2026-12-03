from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterator

import requests

HTTP_TIMEOUT = 15


class ProviderError(Exception):
    """A provider call failed (network, quota, revoked token, ...)."""


@dataclass
class TokenData:
    access_token: str
    refresh_token: str = ""
    expires_at: datetime | None = None
    scope: str = ""


@dataclass
class AccountInfo:
    external_id: str
    display_name: str
    handle: str = ""
    profile_url: str = ""
    avatar_url: str = ""
    uploads_playlist_id: str = ""


@dataclass
class RemoteVideo:
    external_id: str
    title: str
    url: str
    description: str = ""
    thumbnail_url: str = ""
    duration_seconds: int = 0
    published_at: datetime | None = None
    view_count: int = 0
    like_count: int = 0
    comment_count: int = 0


class BaseProvider:
    platform = ""
    label = ""
    supports_oauth = True

    def is_configured(self) -> bool:
        raise NotImplementedError

    def authorization_url(self, state: str, redirect_uri: str) -> str:
        raise NotImplementedError

    def exchange_code(self, code: str, redirect_uri: str) -> TokenData:
        raise NotImplementedError

    def refresh(self, refresh_token: str) -> TokenData:
        raise NotImplementedError

    def fetch_account(self, access_token: str) -> AccountInfo:
        raise NotImplementedError

    def iter_videos(
        self, access_token: str, account_info: AccountInfo, limit: int
    ) -> Iterator[RemoteVideo]:
        raise NotImplementedError

    # -- helpers -----------------------------------------------------------
    @staticmethod
    def http(method: str, url: str, **kwargs) -> dict:
        try:
            response = requests.request(
                method, url, timeout=HTTP_TIMEOUT, **kwargs
            )
        except requests.RequestException as exc:
            raise ProviderError(f"Network error: {exc}") from exc

        if response.status_code >= 400:
            try:
                detail = response.json()
            except ValueError:
                detail = response.text[:300]
            raise ProviderError(f"HTTP {response.status_code}: {detail}")

        try:
            return response.json()
        except ValueError as exc:
            raise ProviderError("Provider returned invalid JSON.") from exc
