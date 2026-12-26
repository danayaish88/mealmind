"""Download the video of an Instagram reel or a TikTok with yt-dlp, for a moment.

    with downloaded_video('https://www.tiktok.com/@cook/video/123') as video:
        if video:            # None on failure
            video.path       # Path to the file; deleted when the block ends
            video.duration   # seconds, or None if the site doesn't say

Blocking, so call it from a background thread. Sites often serve the picture
and the sound as separate files; joining them needs the ffmpeg program on the
PATH (the `ffmpeg` pip package doesn't include it).
"""

import logging
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

import yt_dlp

from .fetch_caption import SOCKET_TIMEOUT, is_supported_url

logger = logging.getLogger(__name__)

# Longer or bigger videos are skipped: they are slow and costly for the AI to watch.
MAX_DURATION = 10 * 60  # seconds
MAX_FILESIZE = 100 * 1024 * 1024  # bytes


class VideoError(Exception):
    """The video couldn't be downloaded: unsupported link, private post, too long…"""


@dataclass
class Video:
    path: Path
    duration: float | None = None


def _reject_long_videos(info: dict, *, incomplete: bool = False) -> str | None:
    """yt-dlp match_filter: a message skips the video, None downloads it."""
    duration = info.get('duration')
    if duration and duration > MAX_DURATION:
        return f'the video is longer than {MAX_DURATION} seconds'
    return None


def _download(url: str, folder: str) -> Video:
    options = {
        'noplaylist': True,
        'playlist_items': '1',  # a post with several videos: just the first
        'quiet': True,
        'no_warnings': True,
        'noprogress': True,
        'socket_timeout': SOCKET_TIMEOUT,
        'paths': {'home': folder},
        'outtmpl': 'video.%(ext)s',
        # Picture with sound if there is any. `res` is the shorter side, so
        # 720 also suits upright videos (720x1280).
        'format': 'bv*+ba/b/bv*',
        'format_sort': ['res:720', 'vcodec:h264', 'ext:mp4:m4a'],
        'merge_output_format': 'mp4',
        'max_filesize': MAX_FILESIZE,
        'match_filter': _reject_long_videos,
    }
    try:
        with yt_dlp.YoutubeDL(options) as ydl:
            info = ydl.extract_info(url, download=True)
    except yt_dlp.utils.DownloadError as error:
        raise VideoError(str(error)) from error
    if info and 'entries' in info:
        info = next(iter(info['entries'] or []), None)
    # yt-dlp skips a video that is too long or too big without an error, so
    # check that there really is a file.
    downloads = (info or {}).get('requested_downloads') or []
    path = Path(downloads[0]['filepath']) if downloads else None
    if path is None or not path.is_file():
        raise VideoError('no video was downloaded (too long, too big, or not a video post)')
    return Video(path=path, duration=info.get('duration'))


@contextmanager
def downloaded_video(url: str) -> Iterator[Video | None]:
    """Download the post's video and delete it when the ``with`` block ends.

    Yields None if it can't be downloaded; the reason is logged as a warning.
    """
    with tempfile.TemporaryDirectory(prefix='crumbs-video-') as folder:
        try:
            if not is_supported_url(url):
                raise VideoError('not an Instagram or TikTok link')
            video = _download(url, folder)
        except VideoError as error:
            logger.warning('Could not download the video of %s: %s', url, error)
            video = None
        yield video
