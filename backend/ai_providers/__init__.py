"""AI providers: one class per API, all sharing the AIProvider interface.

    provider = get_provider()  # the one named by settings.AI_PROVIDER
    if provider.is_configured():
        data = provider.complete_json(system_prompt, text, schema, 'recipe')

Add a provider by subclassing AIProvider in its own module and listing it in
PROVIDERS.
"""

from django.conf import settings

from .base import AIProvider, ProviderError
from .gemini_provider import GeminiProvider
from .groq_provider import GroqProvider

PROVIDERS: dict[str, type[AIProvider]] = {
    GroqProvider.name: GroqProvider,
    GeminiProvider.name: GeminiProvider,
}


def get_provider(name: str | None = None) -> AIProvider:
    """Return the provider called ``name``, or settings.AI_PROVIDER by default."""
    name = (name or settings.AI_PROVIDER).lower()
    try:
        return PROVIDERS[name]()
    except KeyError:
        raise ValueError(f'Unknown AI provider {name!r}; choose from {", ".join(PROVIDERS)}') from None


__all__ = ['AIProvider', 'GeminiProvider', 'GroqProvider', 'PROVIDERS', 'ProviderError', 'get_provider']
