from __future__ import annotations

import logging
import os
from abc import ABC, abstractmethod

import requests

from app.core.config import settings


logger = logging.getLogger(__name__)


class LLMClientError(RuntimeError):
    pass


class BaseLLMClient(ABC):
    @abstractmethod
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        raise NotImplementedError


class MockLLMClient(BaseLLMClient):
    def generate(self, system_prompt: str, user_prompt: str) -> str:
        _ = system_prompt
        logger.info("LLM generate via MockLLMClient")
        return f"[MOCK] {user_prompt[:300]}"


class OpenAICompatibleLLMClient(BaseLLMClient):
    def __init__(
        self,
        api_key: str,
        base_url: str,
        model: str,
        timeout_seconds: int = 15,
    ) -> None:
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._timeout_seconds = timeout_seconds

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        url = f"{self._base_url}/chat/completions"
        logger.info("LLM request started: provider=openai_compatible model=%s base_url=%s", self._model, self._base_url)
        payload = {
            "model": self._model,
            "temperature": 0,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
        }

        try:
            response = requests.post(url, json=payload, headers=headers, timeout=self._timeout_seconds)
        except Exception as exc:
            logger.exception("LLM request failed before response")
            raise LLMClientError(f"Failed to call LLM endpoint: {exc}") from exc

        if response.status_code >= 400:
            logger.error("LLM request failed: status=%s body=%s", response.status_code, response.text[:400])
            raise LLMClientError(f"LLM endpoint returned HTTP {response.status_code}: {response.text[:400]}")

        try:
            data = response.json()
            logger.info("LLM request finished successfully")
            return str(data["choices"][0]["message"]["content"]).strip()
        except Exception as exc:
            logger.exception("LLM response parsing failed")
            raise LLMClientError("LLM response parsing failed") from exc


def create_llm_client() -> BaseLLMClient | None:
    provider = settings.LLM_PROVIDER.strip().lower()
    logger.info("LLM client init requested: provider=%s", provider or "none")

    if provider in {"", "none", "disabled"}:
        logger.info("LLM disabled, will use template responses")
        return None
    if provider == "mock":
        logger.info("LLM client initialized: MockLLMClient")
        return MockLLMClient()
    if provider == "openai_compatible":
        if not settings.LLM_API_KEY:
            logger.warning("LLM provider=openai_compatible but LLM_API_KEY is empty, fallback to template")
            return None
        base_url = os.getenv("OPENAI_COMPATIBLE_BASE_URL", "https://api.openai.com/v1")
        model = os.getenv("OPENAI_COMPATIBLE_MODEL", "gpt-4o-mini")
        logger.info("LLM client initialized: OpenAICompatibleLLMClient model=%s base_url=%s", model, base_url)
        return OpenAICompatibleLLMClient(
            api_key=settings.LLM_API_KEY,
            base_url=base_url,
            model=model,
        )
    logger.warning("LLM provider is unknown: %s. Fallback to template responses", provider)
    return None
