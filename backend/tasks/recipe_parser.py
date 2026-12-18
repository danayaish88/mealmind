"""Turn a post's caption into a structured recipe with Groq.

The caption is sent to a Groq-hosted model with a strict JSON schema
(Structured Outputs), so the reply always has the same shape:

    parsed = parse_caption('Crispy rice salad. 2 cups rice, 1 tbsp soy sauce...')
    parsed.ingredients  # [{'name': 'rice', 'amount': 2, 'unit': 'cups'}, ...]
    parsed.steps        # ['Cook the rice.', ...]
    parsed.servings     # 2, or None if the caption doesn't say

``parse_caption`` returns None, and logs why, if Groq fails or replies with
bad JSON. Needs GROQ_API_KEY in backend/.env: without it, ``is_configured()``
is False and ``parse_caption`` returns None without calling Groq.
"""

import json
import logging
from dataclasses import dataclass, field

from django.conf import settings
from groq import Groq, GroqError

logger = logging.getLogger(__name__)

# How long one request to Groq may take, in seconds.
REQUEST_TIMEOUT = 30

SYSTEM_PROMPT = """\
You read the caption of a cooking video from Instagram or TikTok and pull out \
the recipe in it.

- List every ingredient the caption names. Put the number in `amount` (convert \
fractions: "1/2" is 0.5) and the unit in `unit` ("g", "cup", "tbsp", "clove"...). \
Use null for an amount that isn't given ("salt to taste") and "" for no unit \
("2 eggs"). Keep the name short and lower case, without the quantity.
- List the steps in order, one short instruction each, in the caption's language.
- `servings` is how many people it feeds, or null if the caption doesn't say.
- Only use what the caption says. Don't invent ingredients, amounts or steps. \
If the caption has no recipe, return empty lists.
- Ignore hashtags, mentions, links and calls to follow or like."""

# Strict mode needs every property listed in `required` and no extra keys;
# optional values are nullable instead.
RECIPE_SCHEMA = {
    'type': 'object',
    'properties': {
        'ingredients': {
            'type': 'array',
            'items': {
                'type': 'object',
                'properties': {
                    'name': {'type': 'string'},
                    'amount': {'type': ['number', 'null']},
                    'unit': {'type': 'string'},
                },
                'required': ['name', 'amount', 'unit'],
                'additionalProperties': False,
            },
        },
        'steps': {'type': 'array', 'items': {'type': 'string'}},
        'servings': {'type': ['integer', 'null']},
    },
    'required': ['ingredients', 'steps', 'servings'],
    'additionalProperties': False,
}


class RecipeParseError(Exception):
    """The caption couldn't be parsed: Groq failed or replied with bad JSON."""


@dataclass
class ParsedRecipe:
    ingredients: list[dict] = field(default_factory=list)
    steps: list[str] = field(default_factory=list)
    servings: int | None = None


def is_configured() -> bool:
    return bool(settings.GROQ_API_KEY)


def _client() -> Groq:
    return Groq(api_key=settings.GROQ_API_KEY, timeout=REQUEST_TIMEOUT, max_retries=2)


def _clean(data: object) -> ParsedRecipe:
    """Check the reply's shape and drop anything empty, so the DB only gets tidy data."""
    if not isinstance(data, dict):
        raise RecipeParseError('Groq did not reply with a JSON object')
    ingredients = []
    for item in data.get('ingredients') or []:
        name = str(item.get('name') or '').strip() if isinstance(item, dict) else ''
        if not name:
            continue
        amount = item.get('amount')
        if isinstance(amount, bool) or not isinstance(amount, (int, float)) or amount <= 0:
            amount = None
        ingredients.append({'name': name, 'amount': amount, 'unit': str(item.get('unit') or '').strip()})
    steps = [str(step).strip() for step in data.get('steps') or [] if str(step).strip()]
    servings = data.get('servings')
    if isinstance(servings, bool) or not isinstance(servings, int) or servings <= 0:
        servings = None
    return ParsedRecipe(ingredients=ingredients, steps=steps, servings=servings)


def parse_caption(caption: str) -> ParsedRecipe | None:
    """Blocking: ask Groq for the recipe in ``caption``.

    Returns None without GROQ_API_KEY, or (logging a warning) if Groq fails.
    """
    if not caption.strip():
        return ParsedRecipe()
    if not is_configured():
        return None
    try:
        return _ask_groq(caption)
    except RecipeParseError as error:
        logger.warning('Could not parse a caption: %s', error)
        return None


def _ask_groq(caption: str) -> ParsedRecipe:
    """Blocking: send ``caption`` to Groq. Failures raise RecipeParseError."""
    try:
        completion = _client().chat.completions.create(
            model=settings.GROQ_MODEL,
            messages=[
                {'role': 'system', 'content': SYSTEM_PROMPT},
                {'role': 'user', 'content': caption},
            ],
            response_format={
                'type': 'json_schema',
                'json_schema': {'name': 'recipe', 'schema': RECIPE_SCHEMA, 'strict': True},
            },
            temperature=0,
        )
    except GroqError as error:
        raise RecipeParseError(str(error)) from error
    content = completion.choices[0].message.content or ''
    try:
        return _clean(json.loads(content))
    except json.JSONDecodeError as error:
        raise RecipeParseError(f'Groq replied with invalid JSON: {content[:200]}') from error
