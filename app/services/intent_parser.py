from __future__ import annotations

import re
from typing import Any

from app.models.domain import ParsedIntent
from app.services.text_preprocessor import TextPreprocessor


class IntentParser:
    _RE_SPACES = re.compile(r"\s+")
    _RE_PUNCT = re.compile(r"[^\w\sа-яёa-z0-9-]", flags=re.IGNORECASE)
    _RE_TOPIC_PATTERNS = (
        re.compile(r"\bкурс(?:ы|а|у|ом|е)?\s+по\s+([а-яёa-z0-9][а-яёa-z0-9\s-]{1,80})", flags=re.IGNORECASE),
        re.compile(r"\bпро\s+([а-яёa-z0-9][а-яёa-z0-9\s-]{1,80})", flags=re.IGNORECASE),
        re.compile(r"\bпо\s+([а-яёa-z0-9][а-яёa-z0-9\s-]{1,80})", flags=re.IGNORECASE),
    )

    def __init__(self, preprocessor: TextPreprocessor | None = None) -> None:
        self._preprocessor = preprocessor or TextPreprocessor()

    def parse(
        self,
        message: str,
        dialog_state: dict[str, Any] | None = None,
        history: list[dict[str, Any] | str] | None = None,
    ) -> ParsedIntent:
        text = self._normalize_text(message)
        tokens = self._preprocessor.preprocess(text)

        topic_query = self._extract_topic_query(text)
        price_pref = "cheap" if self._has_any(text, ("дорого", "подешевле", "дешевле")) else None
        discount_only = self._has_any(text, ("скидка", "со скидкой"))
        complexity_pref = "simpler" if self._has_any(text, ("попроще", "для начинающих", "базовый")) else None
        followup_type = "more_options" if self._has_any(text, ("еще", "ещё", "покажи еще", "покажи ещё", "другие")) else None

        if topic_query is None and self._is_modifier_only(topic_tokens=tokens):
            topic_query = self._topic_from_state(dialog_state) or self._topic_from_history(history)

        return ParsedIntent(
            topic_query=topic_query,
            price_pref=price_pref,
            discount_only=discount_only,
            complexity_pref=complexity_pref,
            followup_type=followup_type,
            fallback_to_top_probability=topic_query is None,
        )

    def _normalize_text(self, text: str) -> str:
        lowered = text.lower()
        no_punct = self._RE_PUNCT.sub(" ", lowered)
        return self._RE_SPACES.sub(" ", no_punct).strip()

    def _extract_topic_query(self, text: str) -> str | None:
        for pattern in self._RE_TOPIC_PATTERNS:
            match = pattern.search(text)
            if not match:
                continue
            topic_raw = match.group(1).strip(" -")
            if not topic_raw:
                continue
            topic_tokens = self._preprocessor.preprocess(topic_raw)
            if not topic_tokens:
                continue
            return " ".join(topic_tokens)
        return None

    def _topic_from_state(self, dialog_state: dict[str, Any] | None) -> str | None:
        if not dialog_state:
            return None
        for key in ("topic_query", "last_topic", "current_topic"):
            value = dialog_state.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return None

    def _topic_from_history(self, history: list[dict[str, Any] | str] | None) -> str | None:
        if not history:
            return None
        for item in reversed(history[-5:]):
            text: str | None = None
            if isinstance(item, str):
                text = item
            elif isinstance(item, dict):
                role = str(item.get("role", "")).lower()
                if role and role != "user":
                    continue
                raw_text = item.get("text") or item.get("message")
                if isinstance(raw_text, str):
                    text = raw_text
            if not text:
                continue
            topic = self._extract_topic_query(self._normalize_text(text))
            if topic:
                return topic
        return None

    def _is_modifier_only(self, topic_tokens: list[str]) -> bool:
        if not topic_tokens:
            return True
        allowed = {
            "дорого",
            "дешево",
            "дешёвый",
            "подешевле",
            "дешевле",
            "скидка",
            "попроще",
            "базовый",
            "начинающий",
            "ещё",
            "еще",
            "другой",
            "показать",
        }
        return all(token in allowed for token in topic_tokens)

    @staticmethod
    def _has_any(text: str, options: tuple[str, ...]) -> bool:
        return any(option in text for option in options)
