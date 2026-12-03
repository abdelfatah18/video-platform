"""Business logic for connecting accounts and synchronising their videos."""

import logging
from dataclasses import dataclass, field
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core import signing
from django.db import transaction
from django.utils import timezone

from apps.videos.models import Video

from .models import SocialAccount
from .providers import get_provider
from .providers.base import ProviderError

logger = logging.getLogger(__name__)

STATE_SALT = "social-oauth-state"
STATE_MAX_AGE = 600  # seconds


def build_redirect_uri(platform: str) -> str:
    base = settings.SOCIAL_OAUTH_REDIRECT_BASE.rstrip("/")
    return f"{base}/api/v1/social/callback/{platform}/"


def make_state(user, platform: str) -> str:
    return signing.dumps({"u": user.pk, "p": platform}, salt=STATE_SALT)


def read_state(state: str, platform: str):
    """Return the staff user the state was issued for, or raise ProviderError."""
    try:
        payload = signing.loads(state, salt=STATE_SALT, max_age=STATE_MAX_AGE)
    except signing.BadSignature as exc:
        raise ProviderError("Invalid or expired state.") from exc
    if payload.get("p") != platform:
        raise ProviderError("State does not match this platform.")
    User = get_user_model()
    user = User.objects.filter(pk=payload.get("u"), is_active=True, is_staff=True).first()
    if user is None:
        raise ProviderError("State refers to an unknown user.")
    return user


def connect_account(user, platform: str, code: str) -> SocialAccount:
    provider = get_provider(platform)
    tokens = provider.exchange_code(code, build_redirect_uri(platform))
    info = provider.fetch_account(tokens.access_token)

    defaults = {
        "owner": user,
        "display_name": info.display_name,
        "handle": info.handle,
        "profile_url": info.profile_url,
        "avatar_url": info.avatar_url,
        "is_oauth_connected": True,
        "access_token": tokens.access_token,
        "token_expires_at": tokens.expires_at,
        "scopes": tokens.scope,
        "is_active": True,
    }
    if tokens.refresh_token:
        defaults["refresh_token"] = tokens.refresh_token

    account, _ = SocialAccount.objects.update_or_create(
        platform=platform, external_id=info.external_id, defaults=defaults
    )
    return account


def ensure_fresh_token(account: SocialAccount, provider) -> str:
    expiring = (
        account.token_expires_at is not None
        and account.token_expires_at <= timezone.now() + timedelta(seconds=60)
    )
    if account.access_token and not expiring:
        return account.access_token
    if not account.refresh_token:
        raise ProviderError("Access token expired and no refresh token is stored. Reconnect the account.")
    tokens = provider.refresh(account.refresh_token)
    account.access_token = tokens.access_token
    account.token_expires_at = tokens.expires_at
    if tokens.refresh_token:
        account.refresh_token = tokens.refresh_token
    account.save(update_fields=["access_token", "token_expires_at", "refresh_token", "updated_at"])
    return account.access_token


@dataclass
class SyncResult:
    created: int = 0
    updated: int = 0
    errors: list = field(default_factory=list)


def _upsert_video(account: SocialAccount, remote) -> bool:
    """Create or refresh one video. Returns True when a new video was created."""
    now = timezone.now()
    video = Video.objects.filter(
        social_account=account, external_id=remote.external_id
    ).first()

    if video is None:
        # Adopt a video the creator already added manually by pasting its URL.
        video = Video.objects.filter(
            social_account__isnull=True,
            source=account.platform,
            external_id=remote.external_id,
        ).first()
        if video is not None:
            video.social_account = account

    if video is None:
        Video.objects.create(
            title=(remote.title or "Untitled")[:200],
            description=remote.description,
            external_url=remote.url,
            thumbnail_url=remote.thumbnail_url,
            duration=remote.duration_seconds,
            social_account=account,
            is_published=settings.SOCIAL_SYNC_AUTO_PUBLISH,
            published_at=remote.published_at,
            external_view_count=remote.view_count,
            external_like_count=remote.like_count,
            external_comment_count=remote.comment_count,
            external_synced_at=now,
        )
        return True

    # Never overwrite what the creator edited (title, description, category...).
    video.thumbnail_url = remote.thumbnail_url or video.thumbnail_url
    video.duration = remote.duration_seconds or video.duration
    video.external_view_count = remote.view_count
    video.external_like_count = remote.like_count
    video.external_comment_count = remote.comment_count
    video.external_synced_at = now
    video.save(
        update_fields=[
            "thumbnail_url",
            "duration",
            "external_view_count",
            "external_like_count",
            "external_comment_count",
            "external_synced_at",
            "social_account",
            "updated_at",
        ]
    )
    return False


def sync_account(account: SocialAccount, max_videos=None) -> SyncResult:
    """Pull the account's public videos into the database.

    Raises ProviderError when the platform call fails; the failure is also
    stored on the account so the dashboard can show it.
    """
    if not account.is_oauth_connected:
        raise ProviderError("This account is not connected through OAuth.")

    provider = get_provider(account.platform)
    limit = max_videos or settings.SOCIAL_SYNC_MAX_VIDEOS
    result = SyncResult()

    try:
        token = ensure_fresh_token(account, provider)
        info = provider.fetch_account(token)
        for remote in provider.iter_videos(token, info, limit):
            with transaction.atomic():
                if _upsert_video(account, remote):
                    result.created += 1
                else:
                    result.updated += 1
    except ProviderError as exc:
        logger.warning("Sync failed for account %s: %s", account.pk, exc)
        account.last_sync_status = SocialAccount.SyncStatus.ERROR
        account.last_sync_error = str(exc)[:1000]
        account.save(update_fields=["last_sync_status", "last_sync_error", "updated_at"])
        raise

    account.last_synced_at = timezone.now()
    account.last_sync_status = SocialAccount.SyncStatus.OK
    account.last_sync_error = ""
    account.videos_synced_count = account.videos.count()
    account.save(
        update_fields=[
            "last_synced_at",
            "last_sync_status",
            "last_sync_error",
            "videos_synced_count",
            "updated_at",
        ]
    )
    return result


def sync_all_accounts() -> dict:
    """Sync every active OAuth account with auto_sync enabled (cron / Celery)."""
    summary = {}
    accounts = SocialAccount.objects.filter(
        is_oauth_connected=True, is_active=True, auto_sync=True
    )
    for account in accounts:
        try:
            result = sync_account(account)
            summary[account.pk] = {"created": result.created, "updated": result.updated}
        except ProviderError as exc:
            summary[account.pk] = {"error": str(exc)}
    return summary
