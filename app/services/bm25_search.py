from __future__ import annotations

from dataclasses import dataclass

from rank_bm25 import BM25Okapi

from app.models.domain import CourseRow
from app.repositories.recommendation_repository import RecommendationRepository
from app.services.text_preprocessor import TextPreprocessor


@dataclass
class UserBM25Index:
    courses: list[CourseRow]
    tokenized_documents: list[list[str]]
    bm25: BM25Okapi


class BM25SearchService:
    def __init__(self, recommendation_repository: RecommendationRepository, preprocessor: TextPreprocessor | None = None) -> None:
        self._recommendation_repository = recommendation_repository
        self._preprocessor = preprocessor or TextPreprocessor()
        self._indexes: dict[str, UserBM25Index] = {}

    def _build_index(self, user_id: str) -> UserBM25Index | None:
        courses = self._recommendation_repository.get_user_recommendations(user_id)
        if not courses:
            return None

        tokenized_documents: list[list[str]] = []
        prepared_courses: list[CourseRow] = []

        for course in courses:
            search_text = f"{course.recommended_course} {course.course_description}".strip()
            tokens = self._preprocessor.preprocess(search_text)
            if not tokens:
                continue
            tokenized_documents.append(tokens)
            prepared_courses.append(course)

        if not tokenized_documents:
            return None

        user_index = UserBM25Index(
            courses=prepared_courses,
            tokenized_documents=tokenized_documents,
            bm25=BM25Okapi(tokenized_documents),
        )
        self._indexes[user_id] = user_index
        return user_index

    def _get_or_create_index(self, user_id: str) -> UserBM25Index | None:
        if user_id in self._indexes:
            return self._indexes[user_id]
        return self._build_index(user_id)

    def search(self, user_id: str, query: str, top_k: int = 5) -> list[CourseRow]:
        scored = self.search_with_scores(user_id=user_id, query=query, top_k=top_k)
        return [row for row, _ in scored]

    def search_with_scores(self, user_id: str, query: str, top_k: int = 5) -> list[tuple[CourseRow, float]]:
        if top_k <= 0:
            return []

        user_key = str(user_id).strip()
        if not user_key:
            return []

        user_index = self._get_or_create_index(user_key)
        if user_index is None:
            return []

        query_tokens = self._preprocessor.preprocess(query)
        if not query_tokens:
            return []

        scores = user_index.bm25.get_scores(query_tokens)
        ranked_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)

        results: list[tuple[CourseRow, float]] = []
        for idx in ranked_indices:
            score = float(scores[idx])
            results.append((user_index.courses[idx], score))
            if len(results) >= top_k:
                break

        return results
