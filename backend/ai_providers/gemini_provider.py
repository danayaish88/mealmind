"""Gemini: JSON replies from text, or from a video (picture and sound) plus text.

Needs GEMINI_API_KEY in backend/.env. GEMINI_MODEL (default gemini-3.8-flash)
must accept video and support Structured Outputs.
"""

import json
import logging
import time
from collections.abc import Generator
from contextlib import contextmanager
from pathlib import Path

from django.conf import settings
from google import genai
from google.genai import types

from .base import AIProvider, ProviderError

logger = logging.getLogger(__name__)

# How long Gemini may take to answer, in seconds. Watching a video is slow.
REQUEST_TIMEOUT = 180

# After an upload, Gemini prepares the video before it can be used: how long to
# wait for that, and how often to check, in seconds.
PROCESSING_TIMEOUT = 120
PROCESSING_INTERVAL = 2


@contextmanager
def _provider_errors() -> Generator[None, None, None]:
    """Turn anything the Gemini library raises into a ProviderError.

    It raises several unrelated kinds of errors (its own, some of them from
    private modules, and its HTTP library's), so this catches them all.
    """
    try:
        yield
    except ProviderError:
        raise
    except Exception as error:
        raise ProviderError(f'{type(error).__name__}: {error}') from error


class GeminiProvider(AIProvider):
    name = 'gemini'

    def is_configured(self) -> bool:
        return bool(settings.GEMINI_API_KEY)

    def _client(self) -> genai.Client:
        return genai.Client(
            api_key=settings.GEMINI_API_KEY,
            http_options=types.HttpOptions(
                timeout=REQUEST_TIMEOUT * 1000,  # milliseconds
                retry_options=types.HttpRetryOptions(attempts=3),
            ),
        )

    def complete_json(self, system_prompt: str, user_message: str, schema: dict, schema_name: str) -> object:
        with _provider_errors(), self._client() as client:
            return self._ask(client, system_prompt, [{'type': 'text', 'text': user_message}], schema)

    def complete_json_from_video(
        self, system_prompt: str, user_message: str, video_path: Path, fps: float, schema: dict, schema_name: str
    ) -> object:
        with _provider_errors(), self._client() as client, self._uploaded(client, video_path) as video:
            content = [
                {
                    'type': 'video',
                    'uri': video.uri,
                    'mime_type': video.mime_type,
                    # The sound is included by default.
                    'processing': {'type': 'static', 'fps': fps},
                },
                {'type': 'text', 'text': user_message},
            ]
            return self._ask(client, system_prompt, content, schema)

    @contextmanager
    def _uploaded(self, client: genai.Client, path: Path) -> Generator[types.File, None, None]:
        """Upload a file, wait until Gemini can use it, and delete it from Google afterwards."""
        file = client.files.upload(file=path)
        try:
            deadline = time.monotonic() + PROCESSING_TIMEOUT
            while file.state == types.FileState.PROCESSING:
                if time.monotonic() > deadline:
                    raise ProviderError('Gemini took too long to prepare the video')
                time.sleep(PROCESSING_INTERVAL)
                file = client.files.get(name=file.name)
            if file.state != types.FileState.ACTIVE:
                raise ProviderError(f'Gemini could not prepare the video ({file.state})')
            yield file
        finally:
            try:
                client.files.delete(name=file.name)
            except Exception as error:
                # Not worth losing the reply over.
                logger.warning('Could not delete %s from Gemini: %s', file.name, error)

    def _ask(self, client: genai.Client, system_prompt: str, content: list[dict], schema: dict) -> object:
        reply = client.interactions.create(
            model=settings.GEMINI_MODEL,
            system_instruction=system_prompt,
            input=content,
            response_format={'type': 'text', 'mime_type': 'application/json', 'schema': schema},
            store=False,  # don't keep the request and reply on Google's side
        )
        if reply.status != 'completed':
            raise ProviderError(f'Gemini did not finish its reply ({reply.status})')
        text = reply.output_text or ''
        try:
            return json.loads(text)
        except json.JSONDecodeError as error:
            raise ProviderError(f'Gemini replied with invalid JSON: {text[:200]}') from error
