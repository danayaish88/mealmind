"""The interface every AI provider implements.

A provider turns a system prompt and a user message into a JSON reply that
follows a given JSON schema. Callers (like ``tasks.recipe_parser``) own the
prompt and the schema; the provider only knows how to talk to its API.
"""

from abc import ABC, abstractmethod
from pathlib import Path


class ProviderError(Exception):
    """The provider failed: network or API error, or a reply that isn't valid JSON."""


class AIProvider(ABC):
    #: Short name used in settings (AI_PROVIDER) and in log messages.
    name: str = ''

    @abstractmethod
    def is_configured(self) -> bool:
        """True when the provider has what it needs (an API key…) to be called."""

    @abstractmethod
    def complete_json(self, system_prompt: str, user_message: str, schema: dict, schema_name: str) -> object:
        """Blocking: ask the model for a reply that matches ``schema`` and return it parsed.

        Raises ProviderError if the request fails or the reply isn't valid JSON.
        """

    def complete_json_from_video(
        self, system_prompt: str, user_message: str, video_path: Path, fps: float, schema: dict, schema_name: str
    ) -> object:
        """Like complete_json, but the model also watches and listens to a video.

        ``fps`` is how many frames per second it looks at. Providers that can't
        read video keep this default, which raises ProviderError.
        """
        raise ProviderError(f'{self.name} cannot read video')
