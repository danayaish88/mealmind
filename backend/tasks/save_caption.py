"""Read a recipe's caption and parse it into a recipe, in the background.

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
from .fetch_caption import fetch_caption

logger = logging.getLogger(__name__)


def save_caption_in_background(recipe_id: int, url: str) -> threading.Thread:
    """Start _save_caption on its own thread and event loop, and return at once.

    Called from the (synchronous) recipe POST after its transaction commits.
    """
    thread = threading.Thread(
        target=_save_caption, args=(recipe_id, url), name=f'caption-{recipe_id}', daemon=True
    )
    thread.start()
    return thread


def _save_caption(recipe_id: int, url: str) -> None:
    """Read the caption of the recipe's post, store it, then parse it into a recipe.

    Runs on its own thread, so it gets its own event loop and DB connection.
    fetch_caption and parse_caption log their own failures: a caption that
    can't be read leaves the recipe's caption '', and one that can't be parsed
    (or GROQ_API_KEY isn't set) leaves it with no ingredients or steps.
    """
    try:
        caption = asyncio.run(fetch_caption(url))
        if not caption:
            return
        Recipe.objects.filter(pk=recipe_id).update(caption=caption)
        parsed = recipe_parser.parse_caption(caption)
        if parsed:
            logger.info('Parsed caption ', extra={'recipe_id': recipe_id, 'url': url})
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
