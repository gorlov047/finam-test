from __future__ import annotations

import logging
from dataclasses import dataclass

from app.services.llm_client import BaseLLMClient, LLMClientError
from app.services.ranker import RankedCourse


logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ResponseGenerationResult:
    message: str
    ranked_courses: list[RankedCourse]
    used_llm: bool


class ResponseGenerator:
    _SYSTEM_PROMPT = (
        "Ты помощник по рекомендациям курсов. "
        "Используй ТОЛЬКО переданный список курсов в заданном порядке. "
        "НЕЛЬЗЯ выдумывать курсы, менять порядок, добавлять внешние данные или ссылки."
    )

    def __init__(self, llm_client: BaseLLMClient | None = None) -> None:
        self._llm_client = llm_client

    def generate(
        self,
        user_message: str,
        ranked_courses: list[RankedCourse],
    ) -> ResponseGenerationResult:
        ordered_courses = list(ranked_courses)

        if not ordered_courses:
            logger.info("Response generated via template: no ranked courses")
            return ResponseGenerationResult(
                message="Не нашел подходящих курсов в ваших weekly-рекомендациях. Могу предложить альтернативные варианты по другим критериям.",
                ranked_courses=ordered_courses,
                used_llm=False,
            )

        template_text = self._build_template_message(user_message=user_message, ranked_courses=ordered_courses)

        if self._llm_client is None:
            logger.info("Response generated via template: llm_client is not configured")
            return ResponseGenerationResult(
                message=template_text,
                ranked_courses=ordered_courses,
                used_llm=False,
            )

        user_prompt = self._build_user_prompt(user_message=user_message, ranked_courses=ordered_courses)
        try:
            llm_text = self._llm_client.generate(self._SYSTEM_PROMPT, user_prompt).strip()
        except LLMClientError as exc:
            logger.warning("Response fallback to template: LLMClientError: %s", exc)
            llm_text = ""
        except Exception:
            logger.exception("Response fallback to template: unexpected LLM error")
            llm_text = ""

        if not llm_text:
            logger.info("Response generated via template: llm returned empty output")
            return ResponseGenerationResult(
                message=template_text,
                ranked_courses=ordered_courses,
                used_llm=False,
            )

        logger.info("Response generated via LLM successfully")
        return ResponseGenerationResult(
            message=llm_text,
            ranked_courses=ordered_courses,
            used_llm=True,
        )

    def _build_user_prompt(self, user_message: str, ranked_courses: list[RankedCourse]) -> str:
        lines: list[str] = [
            f"Запрос клиента: {user_message}",
            "Сформулируй короткий ответ на русском.",
            "Список курсов (используй только их в том же порядке):",
        ]
        for idx, item in enumerate(ranked_courses, start=1):
            course = item.course
            lines.append(
                f"{idx}. {course.recommended_course} | цена: {int(course.price)} | "
                f"скидка: {int(course.discount)}% | вероятность: {int(course.probability)} | причина: {item.reason}"
            )
        return "\n".join(lines)

    def _build_template_message(self, user_message: str, ranked_courses: list[RankedCourse]) -> str:
        _ = user_message
        lines = ["Подобрал для вас топ-курсы из weekly-рекомендаций:"]
        for idx, item in enumerate(ranked_courses, start=1):
            course = item.course
            lines.append(
                f"{idx}) {course.recommended_course} — {int(course.price)} ₽, скидка {int(course.discount)}%, "
                f"релевантность {int(course.probability)}%. Причина: {item.reason}."
            )
        return "\n".join(lines)
