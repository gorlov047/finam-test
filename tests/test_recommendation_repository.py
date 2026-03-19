from __future__ import annotations

import pytest

from app.repositories.recommendation_repository import RecommendationRepository, RepositoryDataError


def test_get_user_recommendations_existing_user() -> None:
    repository = RecommendationRepository(data_path="df.csv")

    recommendations = repository.get_user_recommendations("1")

    assert recommendations
    assert all(item.user_id == "1" for item in recommendations)
    assert repository.user_exists("1") is True


def test_get_user_recommendations_missing_user() -> None:
    repository = RecommendationRepository(data_path="df.csv")

    recommendations = repository.get_user_recommendations("999999999")

    assert recommendations == []
    assert repository.user_exists("999999999") is False


def test_empty_csv_raises_error(tmp_path) -> None:
    empty_csv = tmp_path / "empty.csv"
    empty_csv.write_text("", encoding="utf-8")

    with pytest.raises(RepositoryDataError):
        RecommendationRepository(data_path=str(empty_csv))
