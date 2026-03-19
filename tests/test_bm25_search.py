from __future__ import annotations

from app.repositories.recommendation_repository import RecommendationRepository
from app.services.bm25_search import BM25SearchService
from app.services.text_preprocessor import TextPreprocessor


def test_text_preprocessor_lemmatizes_russian_word_forms() -> None:
    preprocessor = TextPreprocessor()

    tokens_1 = preprocessor.preprocess("акции")
    tokens_2 = preprocessor.preprocess("акций")
    tokens_3 = preprocessor.preprocess("акциям")

    assert tokens_1 == ["акция"]
    assert tokens_2 == ["акция"]
    assert tokens_3 == ["акция"]


def test_bm25_search_works_by_current_user_only_and_handles_word_forms(tmp_path) -> None:
    csv_path = tmp_path / "recommendations.csv"
    csv_path.write_text(
        "\n".join(
            [
                "user_id,recommended_course,course_description,probability,price,discount",
                "1,Основы инвестиций в акции,Изучаем акции и фондовый рынок,90,10000,10%",
                "1,Курс по облигациям,Доходность облигаций и риски,80,8000,5%",
                "2,Продвинутая торговля акциями,Стратегии для активной торговли акциями,99,20000,20%",
            ]
        ),
        encoding="utf-8",
    )

    repository = RecommendationRepository(data_path=str(csv_path))
    service = BM25SearchService(recommendation_repository=repository)

    results = service.search(user_id="1", query="курс по акциям", top_k=3)

    assert results
    assert results[0].user_id == "1"
    assert "акции" in results[0].recommended_course.lower() or "акции" in results[0].course_description.lower()
    assert all(item.user_id == "1" for item in results)
