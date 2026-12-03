from .base import BaseProvider, ProviderError
from .youtube import YouTubeProvider

# Platforms with a real OAuth + sync implementation.
# Facebook / Instagram / TikTok pages are supported as manual profile links
# plus pasted video URLs (see apps.videos.embeds); their official APIs require
# app review and can be added here later as new providers.
PROVIDERS: dict[str, BaseProvider] = {
    YouTubeProvider.platform: YouTubeProvider(),
}


def get_provider(platform: str) -> BaseProvider:
    try:
        return PROVIDERS[platform]
    except KeyError as exc:
        raise ProviderError(f"Platform '{platform}' does not support OAuth sync.") from exc
