"""Groq: chat completions with a strict JSON schema (Structured Outputs).

Needs GROQ_API_KEY in backend/.env. GROQ_MODEL (default openai/gpt-oss-120b)
must support Structured Outputs (json_schema).
"""

import json

from django.conf import settings
from groq import Groq, GroqError

from .base import AIProvider, ProviderError

# How long one request to Groq may take, in seconds.
REQUEST_TIMEOUT = 30


class GroqProvider(AIProvider):
    name = 'groq'

    def is_configured(self) -> bool:
        return bool(settings.GROQ_API_KEY)

    def _client(self) -> Groq:
        return Groq(api_key=settings.GROQ_API_KEY, timeout=REQUEST_TIMEOUT, max_retries=2)

    def complete_json(self, system_prompt: str, user_message: str, schema: dict, schema_name: str) -> object:
        try:
            completion = self._client().chat.completions.create(
                model=settings.GROQ_MODEL,
                messages=[
                    {'role': 'system', 'content': system_prompt},
                    {'role': 'user', 'content': user_message},
                ],
                response_format={
                    'type': 'json_schema',
                    'json_schema': {'name': schema_name, 'schema': schema, 'strict': True},
                },
                temperature=0,
            )
        except GroqError as error:
            raise ProviderError(str(error)) from error
        content = completion.choices[0].message.content or ''
        try:
            return json.loads(content)
        except json.JSONDecodeError as error:
            raise ProviderError(f'Groq replied with invalid JSON: {content[:200]}') from error
