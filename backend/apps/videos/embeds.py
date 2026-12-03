"""Recognise pasted video links and build safe embed URLs.

Only an allow-list of platforms is accepted, so a creator cannot (by mistake or
because an account is compromised) embed arbitrary third-party pages.
"""

import re
from dataclasses import dataclass
from urllib.parse import parse_qs, quote, urlparse

SUPPORTED_PLATFORMS = ("youtube", "vimeo", "facebook", "instagram", "tiktok")

_YT_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")


@dataclass(frozen=True)
class EmbedInfo:
    platform: str
    external_id: str
    embed_url: str


def _host(parsed):
    host = (parsed.hostname or "").lower()
    for prefix in ("www.", "m."):
        if host.startswith(prefix):
            host = host[len(prefix):]
    return host


def _youtube(host, parsed):
    video_id = ""
    parts = [p for p in parsed.path.split("/") if p]
    if host == "youtu.be":
        video_id = parts[0] if parts else ""
    elif host in {"youtube.com", "music.youtube.com", "youtube-nocookie.com"}:
        if parsed.path == "/watch":
            video_id = parse_qs(parsed.query).get("v", [""])[0]
        elif len(parts) >= 2 and parts[0] in {"shorts", "embed", "live"}:
            video_id = parts[1]
    if not _YT_ID.match(video_id):
        return None
    return EmbedInfo(
        "youtube",
        video_id,
        f"https://www.youtube-nocookie.com/embed/{video_id}",
    )


def _vimeo(parsed):
    match = re.search(r"/(\d+)/?$", parsed.path)
    if not match:
        return None
    video_id = match.group(1)
    return EmbedInfo("vimeo", video_id, f"https://player.vimeo.com/video/{video_id}")


def _facebook(host, parsed, url):
    path = parsed.path
    match = re.search(r"/(?:videos|reel)/(\d+)", path)
    video_id = match.group(1) if match else ""
    if not video_id and path.rstrip("/") == "/watch":
        video_id = parse_qs(parsed.query).get("v", [""])[0]
    if not video_id and host == "fb.watch":
        video_id = path.strip("/")
    if not video_id:
        return None
    embed = (
        "https://www.facebook.com/plugins/video.php?href="
        f"{quote(url, safe='')}&show_text=false"
    )
    return EmbedInfo("facebook", video_id[:100], embed)


def _instagram(parsed):
    match = re.match(r"^/(reel|reels|p|tv)/([A-Za-z0-9_-]+)/?", parsed.path)
    if not match:
        return None
    kind = "reel" if match.group(1) in {"reel", "reels"} else match.group(1)
    code = match.group(2)
    return EmbedInfo("instagram", code, f"https://www.instagram.com/{kind}/{code}/embed")


def _tiktok(parsed):
    match = re.search(r"/video/(\d+)", parsed.path)
    if not match:
        return None
    video_id = match.group(1)
    return EmbedInfo("tiktok", video_id, f"https://www.tiktok.com/embed/v2/{video_id}")


def parse_external_url(url):
    """Return EmbedInfo for a supported video URL, otherwise None."""
    url = (url or "").strip()
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        return None

    host = _host(parsed)
    if host in {"youtu.be", "youtube.com", "music.youtube.com", "youtube-nocookie.com"}:
        return _youtube(host, parsed)
    if host in {"vimeo.com", "player.vimeo.com"}:
        return _vimeo(parsed)
    if host in {"facebook.com", "fb.watch", "fb.com"}:
        return _facebook(host, parsed, url)
    if host == "instagram.com":
        return _instagram(parsed)
    if host == "tiktok.com":
        return _tiktok(parsed)
    return None
