"""Read the caption of an Instagram reel or a TikTok with yt-dlp.

yt-dlp is blocking (it does its own HTTP requests), so the work runs in a
worker thread with ``asyncio.to_thread`` and the event loop stays free. Only
the post's metadata is fetched: nothing is downloaded, so ffmpeg isn't needed.

    caption = await fetch_caption('https://www.tiktok.com/@cook/video/123')  # '' on failure
    captions = await fetch_captions([reel_url, tiktok_url])

From synchronous code (a view, a management command), wrap it in
``asyncio.run(...)`` or ``asgiref.sync.async_to_sync(fetch_caption)(url)``.
"""

import asyncio
import logging
from urllib.parse import urlsplit

import yt_dlp

logger = logging.getLogger(__name__)

# Hosts a cook can share a recipe from. Subdomains (www., vm., m.) count too.
SUPPORTED_HOSTS = ('instagram.com', 'tiktok.com')

# How long one request to Instagram or TikTok may hang, in seconds.
SOCKET_TIMEOUT = 15

YDL_OPTIONS = {
    'skip_download': True,
    'noplaylist': True,
    'quiet': True,
    'no_warnings': True,
    'socket_timeout': SOCKET_TIMEOUT,
}


class CaptionError(Exception):
    """The caption couldn't be read: unsupported link, private post, network error…"""


def is_supported_url(url: str) -> bool:
    parts = urlsplit(url)
    host = (parts.hostname or '').lower()
    return parts.scheme in ('http', 'https') and any(
        host == supported or host.endswith('.' + supported) for supported in SUPPORTED_HOSTS
    )


def _read_caption(url: str) -> str:
    """Blocking: ask yt-dlp for the post's metadata and return its caption."""
    try:
        with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:
            info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as error:
        raise CaptionError(str(error)) from error
    if not info:
        raise CaptionError(f'No post found at {url}')
    # Both extractors put the caption in `description`; fall back to `title`,
    # which yt-dlp builds from the caption when the description is missing.
    return (info.get('description') or info.get('title') or '').strip()


async def fetch_caption(url: str) -> str:
    """Return the caption of an Instagram reel or a TikTok.

    Returns '' if the post has no caption or it can't be read (unsupported
    link, private post, network error…); a failure is logged as a warning.
    """
    try:
        if not is_supported_url(url):
            raise CaptionError(f'Not an Instagram or TikTok link: {url}')
        return await asyncio.to_thread(_read_caption, url)
    except CaptionError as error:
        logger.warning('Could not read the caption of %s: %s', url, error)
        return ''


async def fetch_captions(urls: list[str]) -> list[str]:
    """Read several captions at once. A failed post gives '' in its place."""
    return await asyncio.gather(*(fetch_caption(url) for url in urls))
