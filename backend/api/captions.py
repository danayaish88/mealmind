"""Read the caption of an Instagram reel or a TikTok with yt-dlp.

yt-dlp is blocking (it does its own HTTP requests), so the work runs in a
worker thread with ``asyncio.to_thread`` and the event loop stays free. Only
the post's metadata is fetched: nothing is downloaded, so ffmpeg isn't needed.

    caption = await fetch_caption('https://www.tiktok.com/@cook/video/123')
    captions = await fetch_captions([reel_url, tiktok_url])

From synchronous code (a view, a management command), wrap it in
``asyncio.run(...)`` or ``asgiref.sync.async_to_sync(fetch_caption)(url)``.
"""

import asyncio
import logging
import threading
from urllib.parse import urlsplit

import yt_dlp
from django.db import connection

from .models import Recipe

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
    """Return the caption of an Instagram reel or a TikTok ('' if it has none)."""
    if not is_supported_url(url):
        raise CaptionError(f'Not an Instagram or TikTok link: {url}')
    return await asyncio.to_thread(_read_caption, url)


async def fetch_captions(urls: list[str]) -> list[str | CaptionError]:
    """Read several captions at once. A failed post gives its CaptionError in place."""
    return await asyncio.gather(*(fetch_caption(url) for url in urls), return_exceptions=True)


def _save_caption(recipe_id: int, url: str) -> None:
    """Read the caption of the recipe's post and store it on the recipe.

    Runs on its own thread, so it gets its own event loop and DB connection.
    A caption that can't be read is logged and the recipe keeps caption ''.
    """
    try:
        caption = asyncio.run(fetch_caption(url))
        Recipe.objects.filter(pk=recipe_id).update(caption=caption)
    except CaptionError as error:
        logger.warning('Could not read the caption of recipe %s (%s): %s', recipe_id, url, error)
    except Exception:
        logger.exception('Caption task failed for recipe %s', recipe_id)
    finally:
        connection.close()


def save_caption_in_background(recipe_id: int, url: str) -> threading.Thread:
    """Start _save_caption on its own thread and event loop, and return at once.

    Called from the (synchronous) recipe POST, so the cook doesn't wait for
    Instagram or TikTok. The task lives in this server process: if the process
    stops first, the caption stays ''.
    """
    thread = threading.Thread(
        target=_save_caption, args=(recipe_id, url), name=f'caption-{recipe_id}', daemon=True
    )
    thread.start()
    return thread
