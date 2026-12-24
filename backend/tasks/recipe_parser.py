"""Turn a post's caption into a structured recipe with an AI provider.

The caption is sent to the provider named by AI_PROVIDER (see ``ai_providers``)
with a strict JSON schema (Structured Outputs), so the reply always has the same shape:

    parsed = parse_caption('Crispy rice salad. 2 cups rice, 1 tbsp soy sauce...')
    parsed.name         # 'Crispy rice salad'
    parsed.tag          # 'Rice'
    parsed.minutes      # 25, or None if it can't be told
    parsed.difficulty   # 'easy', 'medium', 'hard', or '' if it can't be told
    parsed.ingredients  # [{'name': 'rice', 'amount': 2, 'amount_max': None, 'unit': 'cups', 'part': ''}, ...]
                        # a range ("2-3 tbsp") gives amount 2, amount_max 3
    parsed.steps        # [{'text': 'Cook the rice.', 'part': ''}, ...]

``part`` is the caption's heading for that group of ingredients or steps
("Sauce", "Chicken"), or '' when the caption doesn't split the recipe up.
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

- `name` is the dish's name, short and in sentence case ("Crispy rice salad"), \
without emoji or hashtags. Use "" if the caption has no recipe.
- `tag` is one short label to file it under: its main ingredient or kind of \
dish, one or two words in sentence case ("Chicken", "Pasta", "Minced meat", \
"Dessert"). Use "" if the caption has no recipe.
- `minutes` is the total time to make it. Use the caption's time if it gives \
one; otherwise estimate it from the steps. Use null only if there's no recipe.
- `difficulty` is "easy", "medium" or "hard", judged from the steps and \
techniques. Use "" only if there's no recipe.
- List every ingredient the caption names. Put the number in `amount` (convert \
fractions: "1/2" is 0.5) and the unit in `unit` ("g", "cup", "tbsp", "clove"...). \
Use null for an amount that isn't given ("salt to taste") and "" for no unit \
("2 eggs"). Keep the name short and lower case, without the quantity.
- For a range ("2-3 tbsp", "2 to 3 cloves"), put the low number in `amount` \
and the high one in `amount_max`. Otherwise `amount_max` is null.
- List the steps in order, one short instruction each, in the caption's language. \
Put the instruction in `text`.
- If the caption splits the recipe into parts under headings ("For the sauce:", \
"Marinade", "Chicken"), set `part` on each ingredient and step to its part's \
heading, short and in sentence case, without "For the" or a colon ("Sauce", \
"Marinade", "Chicken"). Use exactly the same wording for the ingredients and \
steps of one part. Use "" when the caption doesn't split it into parts, and for \
items outside any part. Don't invent parts.
- `servings` is how many people it feeds, or null if the caption doesn't say.
- Only use what the caption says. Don't invent ingredients, amounts or steps. \
If the caption has no recipe, return empty lists.
- Ignore hashtags, mentions, links and calls to follow or like."""

# Strict mode needs every property listed in `required` and no extra keys;
# optional values are nullable instead.
RECIPE_SCHEMA = {
    'type': 'object',
    'properties': {
        'name': {'type': 'string'},
        'tag': {'type': 'string'},
        'minutes': {'type': ['integer', 'null']},
        'difficulty': {'type': 'string', 'enum': ['easy', 'medium', 'hard', '']},
        'ingredients': {
            'type': 'array',
            'items': {
                'type': 'object',
                'properties': {
                    'name': {'type': 'string'},
                    'amount': {'type': ['number', 'null']},
                    'amount_max': {'type': ['number', 'null']},
                    'unit': {'type': 'string'},
                    'part': {'type': 'string'},
                },
                'required': ['name', 'amount', 'amount_max', 'unit', 'part'],
                'additionalProperties': False,
            },
        },
        'steps': {
            'type': 'array',
            'items': {
                'type': 'object',
                'properties': {
                    'text': {'type': 'string'},
                    'part': {'type': 'string'},
                },
                'required': ['text', 'part'],
                'additionalProperties': False,
            },
        },
        'servings': {'type': ['integer', 'null']},
    },
    'required': ['name', 'tag', 'minutes', 'difficulty', 'ingredients', 'steps', 'servings'],
    'additionalProperties': False,
}


class RecipeParseError(Exception):
    """The provider's reply doesn't have the recipe's shape."""


# The Recipe model's limits (api/models.py).
MAX_NAME_LENGTH = 120
MAX_TAG_LENGTH = 40
# A part's heading ("Sauce") is a short label like a tag.
MAX_PART_LENGTH = 40
DIFFICULTIES = ('easy', 'medium', 'hard')


@dataclass
class ParsedRecipe:
    name: str = ''
    tag: str = ''
    minutes: int | None = None
    difficulty: str = ''
    ingredients: list[dict] = field(default_factory=list)
    steps: list[dict] = field(default_factory=list)
    servings: int | None = None


def _positive_int(value: object) -> int | None:
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return None
    return value


def _positive_number(value: object) -> float | int | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
        return None
    return value


def _part(item: dict) -> str:
    return str(item.get('part') or '').strip().rstrip(':').strip()[:MAX_PART_LENGTH]


def _clean(data: object) -> ParsedRecipe:
    """Check the reply's shape and drop anything empty, so the DB only gets tidy data."""
    if not isinstance(data, dict):
        raise RecipeParseError('the reply is not a JSON object')
    name = str(data.get('name') or '').strip()[:MAX_NAME_LENGTH]
    tag = str(data.get('tag') or '').strip()[:MAX_TAG_LENGTH]
    difficulty = str(data.get('difficulty') or '').strip().lower()
    if difficulty not in DIFFICULTIES:
        difficulty = ''
    ingredients = []
    for item in data.get('ingredients') or []:
        item_name = str(item.get('name') or '').strip() if isinstance(item, dict) else ''
        if not item_name:
            continue
        amount = _positive_number(item.get('amount'))
        amount_max = _positive_number(item.get('amount_max'))
        # A range needs a low end and a high end above it.
        if amount is None or amount_max is None or amount_max <= amount:
            amount_max = None
        ingredients.append({
            'name': item_name,
            'amount': amount,
            'amount_max': amount_max,
            'unit': str(item.get('unit') or '').strip(),
            'part': _part(item),
        })
    steps = []
    for step in data.get('steps') or []:
        # Accept a bare string too, as steps were before they had parts.
        if not isinstance(step, dict):
            step = {'text': step}
        text = str(step.get('text') or '').strip()
        if text:
            steps.append({'text': text, 'part': _part(step)})
    return ParsedRecipe(
        name=name,
        tag=tag,
        minutes=_positive_int(data.get('minutes')),
        difficulty=difficulty,
        ingredients=ingredients,
        steps=steps,
        servings=_positive_int(data.get('servings')),
    )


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
