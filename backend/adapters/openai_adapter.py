"""
DeepSeek Adapter (OpenAI Compatible)
"""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional

from openai import OpenAI, APIError, APITimeoutError, RateLimitError
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from backend.config import settings
from backend.utils.exceptions import ModelAdapterError
from backend.utils.logger import logger


@dataclass
class ModelResponse:
    text: str
    latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    model: str
    raw_finish_reason: Optional[str] = None


class ModelAdapter:
    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 512,
        model: Optional[str] = None,
    ) -> ModelResponse:
        raise NotImplementedError


class DeepSeekAdapter(ModelAdapter):
    """DeepSeek Chat Adapter."""

    def __init__(self, api_key: Optional[str] = None):
        self._client = OpenAI(
            api_key=api_key or settings.deepseek_api_key,
            base_url="https://api.deepseek.com/v1",
            timeout=settings.openai_timeout_seconds,
        )

    @retry(
        reraise=True,
        stop=stop_after_attempt(settings.openai_max_retries),
        wait=wait_exponential(multiplier=1, min=1, max=10),
        retry=retry_if_exception_type((APITimeoutError, RateLimitError)),
    )
    def _call_api(self, **kwargs):
        return self._client.chat.completions.create(**kwargs)

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 512,
        model: Optional[str] = None,
    ) -> ModelResponse:

        target_model = model or settings.deepseek_default_model

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})

        messages.append({"role": "user", "content": prompt})

        start = time.perf_counter()

        try:
            response = self._call_api(
                model=target_model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
            )

        except (APIError, APITimeoutError, RateLimitError) as exc:
            logger.error(f"DeepSeek API call failed: {exc}")
            raise ModelAdapterError(str(exc)) from exc

        except Exception as exc:
            logger.exception("Unexpected DeepSeek error")
            raise ModelAdapterError(str(exc)) from exc

        latency_ms = (time.perf_counter() - start) * 1000

        choice = response.choices[0]
        usage = response.usage

        return ModelResponse(
            text=choice.message.content or "",
            latency_ms=latency_ms,
            prompt_tokens=usage.prompt_tokens if usage else 0,
            completion_tokens=usage.completion_tokens if usage else 0,
            model=target_model,
            raw_finish_reason=choice.finish_reason,
        )


_default_adapter: Optional[DeepSeekAdapter] = None


def get_openai_adapter() -> DeepSeekAdapter:
    """Keeps the same function name so the rest of your project doesn't change."""
    global _default_adapter

    if _default_adapter is None:
        _default_adapter = DeepSeekAdapter()

    return _default_adapter