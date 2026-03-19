from __future__ import annotations

from dataclasses import dataclass

from app.models.domain import CourseRow, ParsedIntent


@dataclass(frozen=True)
class WeightProfile:
    w_prob: float
    w_bm25: float
    w_disc: float
    w_price: float
    w_simple: float


@dataclass(frozen=True)
class RankedCourse:
    course: CourseRow
    final_score: float
    reason: str
    profile: str


class Ranker:
    SIMPLE_MARKERS = (
        "для начинающих",
        "базов",
        "основы",
        "простой",
        "попроще",
        "с нуля",
    )

    WEIGHT_PROFILES: dict[str, WeightProfile] = {
        "default": WeightProfile(w_prob=0.75, w_bm25=0.05, w_disc=0.10, w_price=0.08, w_simple=0.02),
        "cheaper_request": WeightProfile(w_prob=0.45, w_bm25=0.05, w_disc=0.10, w_price=0.35, w_simple=0.05),
        "discount_request": WeightProfile(w_prob=0.45, w_bm25=0.05, w_disc=0.40, w_price=0.05, w_simple=0.05),
        "topic_search": WeightProfile(w_prob=0.35, w_bm25=0.50, w_disc=0.05, w_price=0.05, w_simple=0.05),
        "simpler_request": WeightProfile(w_prob=0.50, w_bm25=0.10, w_disc=0.05, w_price=0.10, w_simple=0.25),
    }

    def rank(
        self,
        courses: list[CourseRow],
        intent: ParsedIntent | None = None,
        bm25_scores: dict[int, float] | None = None,
        top_n: int = 3,
    ) -> list[RankedCourse]:
        if not courses or top_n <= 0:
            return []

        parsed_intent = intent or ParsedIntent()
        profile_name = self._resolve_profile(parsed_intent)
        weights = self.WEIGHT_PROFILES[profile_name]

        prob_values = [item.probability for item in courses]
        price_values = [item.price for item in courses]
        discount_values = [item.discount for item in courses]
        bm25_values = [float((bm25_scores or {}).get(index, 0.0)) for index in range(len(courses))]
        simple_values = [self._simplicity_score(item) for item in courses]

        prob_norm = self._minmax(prob_values)
        price_norm = self._minmax(price_values)
        discount_norm = self._minmax(discount_values)
        bm25_norm = self._minmax(bm25_values)

        ranked_items: list[RankedCourse] = []
        for idx, course in enumerate(courses):
            final_score = (
                weights.w_prob * prob_norm[idx]
                + weights.w_bm25 * bm25_norm[idx]
                + weights.w_disc * discount_norm[idx]
                - weights.w_price * price_norm[idx]
                + weights.w_simple * simple_values[idx]
            )
            reason = self._build_reason(
                prob=prob_norm[idx],
                bm25=bm25_norm[idx],
                discount=discount_norm[idx],
                price=price_norm[idx],
                simple=simple_values[idx],
                profile_name=profile_name,
            )
            ranked_items.append(
                RankedCourse(
                    course=course,
                    final_score=round(final_score, 6),
                    reason=reason,
                    profile=profile_name,
                )
            )

        ranked_items.sort(key=lambda item: item.final_score, reverse=True)
        return ranked_items[:top_n]

    def _resolve_profile(self, intent: ParsedIntent) -> str:
        if intent.discount_only:
            return "discount_request"
        if intent.price_pref == "cheap":
            return "cheaper_request"
        if intent.complexity_pref == "simpler":
            return "simpler_request"
        if intent.topic_query:
            return "topic_search"
        return "default"

    @staticmethod
    def _minmax(values: list[float]) -> list[float]:
        if not values:
            return []
        min_value = min(values)
        max_value = max(values)
        if max_value == min_value:
            return [0.0 for _ in values]
        return [(value - min_value) / (max_value - min_value) for value in values]

    def _simplicity_score(self, course: CourseRow) -> float:
        text = f"{course.recommended_course} {course.course_description}".lower()
        return 1.0 if any(marker in text for marker in self.SIMPLE_MARKERS) else 0.0

    @staticmethod
    def _build_reason(
        prob: float,
        bm25: float,
        discount: float,
        price: float,
        simple: float,
        profile_name: str,
    ) -> str:
        reason_parts: list[str] = []

        if prob >= 0.7:
            reason_parts.append("высокая релевантность")
        if bm25 >= 0.7 and profile_name == "topic_search":
            reason_parts.append("сильное тематическое совпадение")
        if discount >= 0.7:
            reason_parts.append("выгодная скидка")
        if price <= 0.3 and profile_name in {"cheaper_request", "default"}:
            reason_parts.append("более доступная цена")
        if simple >= 1.0 and profile_name == "simpler_request":
            reason_parts.append("подходит для начинающих")

        if not reason_parts:
            reason_parts.append("сбалансированный вариант")

        return ", ".join(reason_parts)
