from __future__ import annotations

from app.models.domain import CourseRow, ParsedIntent
from app.services.ranker import Ranker


def _courses() -> list[CourseRow]:
    return [
        CourseRow(
            user_id="1",
            recommended_course="Продвинутые акции",
            course_description="Сложные стратегии",
            probability=95,
            price=50000,
            discount=5,
        ),
        CourseRow(
            user_id="1",
            recommended_course="Базовый курс по инвестициям",
            course_description="Для начинающих инвесторов",
            probability=85,
            price=7000,
            discount=10,
        ),
        CourseRow(
            user_id="1",
            recommended_course="ETF и индексные фонды",
            course_description="Скидка и долгосрочный подход",
            probability=80,
            price=12000,
            discount=40,
        ),
        CourseRow(
            user_id="1",
            recommended_course="Облигации с нуля",
            course_description="Просто и недорого для начинающих",
            probability=70,
            price=3000,
            discount=15,
        ),
    ]


def test_ranker_default_returns_top_by_relevance() -> None:
    ranker = Ranker()

    ranked = ranker.rank(courses=_courses(), intent=ParsedIntent(), top_n=3)

    assert len(ranked) == 3
    assert ranked[0].course.recommended_course == "Продвинутые акции"
    assert ranked[0].profile == "default"


def test_ranker_cheaper_request_shifts_to_lower_prices() -> None:
    ranker = Ranker()

    default_ranked = ranker.rank(courses=_courses(), intent=ParsedIntent(), top_n=3)
    cheaper_ranked = ranker.rank(courses=_courses(), intent=ParsedIntent(price_pref="cheap"), top_n=3)

    assert cheaper_ranked[0].profile == "cheaper_request"
    assert cheaper_ranked[0].course.price < default_ranked[0].course.price


def test_ranker_discount_request_prioritizes_discount() -> None:
    ranker = Ranker()

    ranked = ranker.rank(courses=_courses(), intent=ParsedIntent(discount_only=True), top_n=3)

    assert ranked[0].profile == "discount_request"
    assert ranked[0].course.recommended_course == "ETF и индексные фонды"


def test_ranker_topic_search_uses_bm25_scores() -> None:
    ranker = Ranker()
    courses = _courses()

    ranked = ranker.rank(
        courses=courses,
        intent=ParsedIntent(topic_query="акция"),
        bm25_scores={0: 0.2, 1: 0.1, 2: 0.1, 3: 1.0},
        top_n=3,
    )

    assert ranked[0].profile == "topic_search"
    assert ranked[0].course.recommended_course == "Облигации с нуля"
