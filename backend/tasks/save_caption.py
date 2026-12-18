"""Read a recipe's caption and parse it into ingredients and steps, in the background.

The task runs on a daemon thread inside the server process, so the cook
doesn't wait for Instagram, TikTok or Groq. If the process stops first, the
work is lost: the caption stays '' (or the recipe stays unparsed).
"""

import asyncio
import logging
import threading

from django.db import connection

from api.models import Recipe

from . import recipe_parser
from .captions import CaptionError, fetch_caption

logger = logging.getLogger(__name__)


def _save_caption(recipe_id: int, url: str) -> None:
    """Read the caption of the recipe's post, store it, then parse it into a recipe.

    Runs on its own thread, so it gets its own event loop and DB connection.
    A caption that can't be read is logged and the recipe keeps caption ''.
    A caption that can't be parsed is logged and the recipe keeps no
    ingredients or steps. Parsing is skipped without GROQ_API_KEY.
    """
    try:
        try:
            caption = asyncio.run(fetch_caption(url))
        except CaptionError as error:
            logger.warning('Could not read the caption of recipe %s (%s): %s', recipe_id, url, error)
            return
        Recipe.objects.filter(pk=recipe_id).update(caption=caption)
        if not caption or not recipe_parser.is_configured():
            return
        try:
            parsed = recipe_parser.parse_caption(caption)
        except recipe_parser.RecipeParseError as error:
            logger.warning('Could not parse the caption of recipe %s: %s', recipe_id, error)
            return
        Recipe.objects.filter(pk=recipe_id).update(
            ingredients=parsed.ingredients, steps=parsed.steps, servings=parsed.servings
        )
    except Exception:
        logger.exception('Caption task failed for recipe %s', recipe_id)
    finally:
        connection.close()


def save_caption_in_background(recipe_id: int, url: str) -> threading.Thread:
    """Start _save_caption on its own thread and event loop, and return at once.

    Called from the (synchronous) recipe POST after its transaction commits.
    """
    thread = threading.Thread(
        target=_save_caption, args=(recipe_id, url), name=f'caption-{recipe_id}', daemon=True
    )
    thread.start()
    return thread
