"""Read a recipe's post (its caption and video) and parse it, in the background.

The task runs on a daemon thread inside the server process, so the cook
doesn't wait for Instagram, TikTok, Gemini or Groq. If the process stops first, the
work is lost: the caption stays '' (or the recipe stays unparsed).
"""

import logging
import threading

from django.db import connection

from api.models import Recipe

from . import recipe_parser
from .fetch_post import Post, fetched_post
from .recipe_parser import ParsedRecipe

logger = logging.getLogger(__name__)


def save_caption_in_background(recipe_id: int, url: str) -> threading.Thread:
    """Start _save_caption on its own thread, and return at once.

    Called from the (synchronous) recipe POST after its transaction commits.
    """
    thread = threading.Thread(
        target=_save_caption, args=(recipe_id, url), name=f'caption-{recipe_id}', daemon=True
    )
    thread.start()
    return thread


def _parse_video(post: Post) -> ParsedRecipe | None:
    """Parse the post's video together with its caption, or return None if that fails.

    Nothing that goes wrong here may stop the caption from being parsed on its own.
    """
    try:
        if not recipe_parser.can_parse_video():
            logger.warning('Video parsing is disabled for this provider.')
            return None
        video = post.download_video()
        return recipe_parser.parse_video(video, post.caption) if video else None
    except Exception:
        logger.exception('Reading the video of %s failed.', post.url)
        return None


def _save_caption(recipe_id: int, url: str) -> None:
    """Store the caption of the recipe's post, then parse the post into a recipe.

    The recipe comes from the video and the caption together. If the video can't
    be used (no GEMINI_API_KEY, a photo post, Gemini is down…) it comes from the
    caption alone. If that fails too, the recipe has no ingredients or steps.

    Runs on its own thread, so it gets its own DB connection. The functions it
    calls log their own failures.
    """
    try:
        with fetched_post(url) as post:
            if post is None:
                return
            caption = post.caption
            if caption:
                Recipe.objects.filter(pk=recipe_id).update(caption=caption)
                # The video can take minutes: don't hold a connection meanwhile.
                # Django opens a new one for the next query.
                connection.close()
            # Inside the block, because the video is deleted when it ends.
            parsed = _parse_video(post)
        source = 'video'
        if parsed is None and caption:
            parsed = recipe_parser.parse_caption(caption)
            source = 'caption'
        if parsed:
            logger.info('Parsed recipe %s from its %s.', recipe_id, source)
            fields = {
                'ingredients': parsed.ingredients,
                'steps': parsed.steps,
                'servings': parsed.servings,
            }
            # Fill in only what the cook left out; never overwrite their own.
            recipe = Recipe.objects.filter(pk=recipe_id).values('name', 'tag', 'minutes', 'difficulty').first()
            if recipe is None:
                return
            for key in ('name', 'tag', 'minutes', 'difficulty'):
                value = getattr(parsed, key)
                if not recipe[key] and value:
                    fields[key] = value
            Recipe.objects.filter(pk=recipe_id).update(**fields)
    except Exception:
        logger.exception('Caption task failed.', extra={'recipe_id': recipe_id})
    finally:
        connection.close()
