"""Turn a post's caption into a structured recipe with an AI provider.

The caption is sent to the provider named by AI_PROVIDER (see ``ai_providers``)
with a strict JSON schema (Structured Outputs), so the reply always has the same shape:

    parsed = parse_caption('Crispy rice salad. 2 cups rice, 1 tbsp soy sauce...')
    parsed.ingredients  # [{'name': 'rice', 'amount': 2, 'unit': 'cups'}, ...]
    parsed.steps        # ['Cook the rice.', ...]
    parsed.servings     # 2, or None if the caption doesn't say

``parse_caption`` returns None, and logs why, if the provider fails or replies
with bad JSON. If the provider isn't configured (for Groq, GROQ_API_KEY isn't
set), the provider's ``is_configured()`` is False and ``parse_caption`` returns
None without calling it.
"""

import logging
from dataclasses import dataclass, field

from ai_providers import ProviderError, get_provider

logger = logging.getLogger(__name__)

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
    """The provider's reply doesn't have the recipe's shape."""


@dataclass
class ParsedRecipe:
    ingredients: list[dict] = field(default_factory=list)
    steps: list[str] = field(default_factory=list)
    servings: int | None = None


def _clean(data: object) -> ParsedRecipe:
    """Check the reply's shape and drop anything empty, so the DB only gets tidy data."""
    if not isinstance(data, dict):
        raise RecipeParseError('the reply is not a JSON object')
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
    """Blocking: ask the AI provider (settings.AI_PROVIDER) for the recipe in ``caption``.

    Returns None if the provider isn't configured, or (logging a warning) if it fails.
    """
    if not caption.strip():
        return ParsedRecipe()
    provider = get_provider()
    if not provider.is_configured():
        return None
    try:
        return _clean(provider.complete_json(SYSTEM_PROMPT, caption, RECIPE_SCHEMA, 'recipe'))
    except (ProviderError, RecipeParseError) as error:
        logger.warning('Could not parse a caption with %s: %s', provider.name, error)
        return None
