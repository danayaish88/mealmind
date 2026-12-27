"""Read an Instagram reel or a TikTok with yt-dlp: its caption and its video.

The post is looked up once. The caption comes with the lookup; the video is
only downloaded if asked for, and a failed download doesn't lose the caption.

    with fetched_post('https://www.tiktok.com/@cook/video/123') as post:
        if post:                           # None if the post can't be read
            post.caption                   # '' if it has none
            video = post.download_video()  # None if it can't be downloaded
            video.path                     # deleted when the `with` block ends
            video.duration                 # seconds, or None if unknown

Blocking, so call it from a background thread. Sites often serve the picture
and the sound as separate files; joining them needs the ffmpeg program on the
PATH (the `ffmpeg` pip package doesn't include it).
"""

import logging
import tempfile
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

import yt_dlp

logger = logging.getLogger(__name__)

# Hosts a cook can share a recipe from. Subdomains (www., vm., m.) count too.
SUPPORTED_HOSTS = ('instagram.com', 'tiktok.com')

# How long one request to Instagram or TikTok may hang, in seconds.
SOCKET_TIMEOUT = 15

# Longer or bigger videos are skipped: they are slow and costly for the AI to watch.
MAX_DURATION = 4 * 60  # seconds
MAX_FILESIZE = 100 * 1024 * 1024  # bytes

YDL_OPTIONS = {
    'noplaylist': True,
    'playlist_items': '1',  # a post with several videos: just the first
    'quiet': True,
    'no_warnings': True,
    'noprogress': True,
    'socket_timeout': SOCKET_TIMEOUT,
    # A photo post has no video, but its caption is still worth reading.
    'ignore_no_formats_error': True,
    'outtmpl': 'video.%(ext)s',
    # Picture with sound if there is any. `res` is the shorter side, so 720
    # also suits upright videos (720x1280).
    'format': 'bv*+ba/b/bv*',
    'format_sort': ['res:720', 'vcodec:h264', 'ext:mp4:m4a'],
    'merge_output_format': 'mp4',
    'max_filesize': MAX_FILESIZE,
}


class PostError(Exception):
    """The post or its video couldn't be read: unsupported link, private post, too long…"""


@dataclass
class Video:
    path: Path
    duration: float | None = None


class Post:
    """A post that has been looked up. Made by fetched_post."""

    def __init__(self, ydl: yt_dlp.YoutubeDL, info: dict, url: str):
        self._ydl = ydl
        self._info = info
        self.url = url
        # Both extractors put the caption in `description`; fall back to `title`,
        # which yt-dlp builds from the caption when the description is missing.
        self.caption: str = (info.get('description') or info.get('title') or '').strip()

    def download_video(self) -> Video | None:
        """Download the video, or return None and log why it can't be."""
        try:
            return self._download()
        except (PostError, yt_dlp.utils.YoutubeDLError) as error:
            logger.warning('Could not download the video of %s: %s', self.url, error)
            return None

    def _download(self) -> Video:
        info = self._info
        if 'entries' in info:
            info = next(iter(info['entries'] or []), None) or {}
        # A TikTok photo post still has its music as an audio-only format.
        if not any(f.get('vcodec') != 'none' for f in info.get('formats') or []):
            raise PostError('the post has no video')
        duration = info.get('duration')
        if duration and duration > MAX_DURATION:
            raise PostError(f'the video is longer than {MAX_DURATION} seconds')
        # Download from the lookup we already have, the way yt-dlp's own
        # --load-info-json does, instead of asking the site again.
        info = self._ydl.sanitize_info(info, remove_private_keys=True)
        result = self._ydl.process_ie_result(info, download=True) or {}
        # yt-dlp skips a video over max_filesize without an error, so check
        # that there really is a file.
        downloads = result.get('requested_downloads') or []
        filepath = downloads[0].get('filepath') if downloads else None
        if not filepath or not Path(filepath).is_file():
            raise PostError('no video was downloaded (it may be too big)')
        return Video(path=Path(filepath), duration=duration)


def is_supported_url(url: str) -> bool:
    parts = urlsplit(url)
    host = (parts.hostname or '').lower()
    return parts.scheme in ('http', 'https') and any(
        host == supported or host.endswith('.' + supported) for supported in SUPPORTED_HOSTS
    )


def _look_up(ydl: yt_dlp.YoutubeDL, url: str) -> Post | None:
    try:
        info = ydl.extract_info(url, download=False)
    except yt_dlp.utils.DownloadError as error:
        logger.warning('Could not read the post %s: %s', url, error)
        return None
    if not info:
        logger.warning('No post found at %s', url)
        return None
    return Post(ydl, info, url)


@contextmanager
def fetched_post(url: str) -> Generator[Post | None, None, None]:
    """Look up a post; its downloaded video is deleted when the ``with`` block ends.

    Yields None if the post can't be read (unsupported link, private post,
    network error…); the reason is logged as a warning.
    """
    if not is_supported_url(url):
        logger.warning('Not an Instagram or TikTok link: %s', url)
        yield None
        return
    with tempfile.TemporaryDirectory(prefix='crumbs-video-') as folder:
        with yt_dlp.YoutubeDL({**YDL_OPTIONS, 'paths': {'home': folder}}) as ydl:
            yield _look_up(ydl, url)
