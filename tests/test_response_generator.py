from __future__ import annotations

from app.models.domain import CourseRow
from app.services.llm_client import MockLLMClient
from app.services.ranker import RankedCourse
from app.services.response_generator import ResponseGenerator


def _ranked_courses() -> list[RankedCourse]:
    return [
        RankedCourse(
            course=CourseRow(
                user_id="1",
                recommended_course="Курс по акциям",
                course_description="Базовый курс",
                probability=95,
                price=10000,
                discount=10,
            ),
            final_score=0.9,
            reason="высокая релевантность",
            profile="default",
        ),
        RankedCourse(
            course=CourseRow(
                user_id="1",
                recommended_course="Курс по облигациям",
                course_description="Сбалансированный подход",
                probability=85,
                price=9000,
                discount=15,
            ),
            final_score=0.7,
            reason="выгодная скидка",
            profile="default",
        ),
    ]


def test_response_generator_works_without_llm() -> None:
    generator = ResponseGenerator(llm_client=None)
    ranked = _ranked_courses()

    result = generator.generate(user_message="что посоветуешь?", ranked_courses=ranked)

    assert result.used_llm is False
    assert "Подобрал для вас топ-курсы" in result.message
    assert result.ranked_courses == ranked


def test_response_generator_can_use_mock_llm() -> None:
    generator = ResponseGenerator(llm_client=MockLLMClient())
    ranked = _ranked_courses()

    result = generator.generate(user_message="хочу курс по акциям", ranked_courses=ranked)

    assert result.used_llm is True
    assert result.message.startswith("[MOCK]")
    assert result.ranked_courses == ranked
