from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pandas as pd

from app.core.config import settings
from app.models.domain import CourseRow


class RepositoryDataError(RuntimeError):
    pass


class RecommendationRepository:
    REQUIRED_COLUMNS = (
        "user_id",
        "recommended_course",
        "course_description",
        "probability",
        "price",
        "discount",
    )

    def __init__(self, data_path: str) -> None:
        self.data_path = Path(data_path)
        self._user_ids: set[str] = set()
        self._df = self._load_dataframe()

    def _load_dataframe(self) -> pd.DataFrame:
        if not self.data_path.exists():
            raise RepositoryDataError(f"CSV file not found: {self.data_path}")

        try:
            df = pd.read_csv(self.data_path, encoding="utf-8-sig")
        except pd.errors.EmptyDataError as exc:
            raise RepositoryDataError("CSV file is empty") from exc
        except Exception as exc:
            raise RepositoryDataError(f"Failed to read CSV: {exc}") from exc

        if df.empty:
            raise RepositoryDataError("CSV contains no rows")

        df.columns = [str(column).strip().lstrip("\ufeff").lower() for column in df.columns]

        required_columns = set(self.REQUIRED_COLUMNS)
        missing_columns = required_columns - set(df.columns)
        if missing_columns:
            missing = ", ".join(sorted(missing_columns))
            raise RepositoryDataError(f"Missing required columns: {missing}")

        normalized = df[list(self.REQUIRED_COLUMNS)].copy()
        normalized["user_id"] = normalized["user_id"].astype(str).str.strip()
        normalized["recommended_course"] = normalized["recommended_course"].astype(str).str.strip()
        normalized["course_description"] = normalized["course_description"].fillna("").astype(str).str.strip()

        normalized["discount"] = (
            normalized["discount"]
            .astype(str)
            .str.replace("%", "", regex=False)
            .str.replace(",", ".", regex=False)
            .str.strip()
        )
        normalized["probability"] = normalized["probability"].astype(str).str.replace(",", ".", regex=False).str.strip()
        normalized["price"] = normalized["price"].astype(str).str.replace(",", ".", regex=False).str.strip()

        normalized["discount"] = pd.to_numeric(normalized["discount"], errors="coerce")
        normalized["probability"] = pd.to_numeric(normalized["probability"], errors="coerce")
        normalized["price"] = pd.to_numeric(normalized["price"], errors="coerce")

        normalized = normalized.dropna(subset=["user_id", "recommended_course", "probability", "price", "discount"])
        normalized = normalized[
            (normalized["user_id"] != "")
            & (normalized["recommended_course"] != "")
            & (normalized["probability"].between(0, 100))
            & (normalized["price"] >= 0)
            & (normalized["discount"].between(0, 100))
        ]

        if normalized.empty:
            raise RepositoryDataError("CSV has no valid recommendation rows")

        self._user_ids = set(normalized["user_id"].unique().tolist())
        return normalized.reset_index(drop=True)

    def user_exists(self, user_id: str) -> bool:
        return str(user_id).strip() in self._user_ids

    def get_user_recommendations(self, user_id: str) -> list[CourseRow]:
        user_key = str(user_id).strip()
        if not user_key:
            return []

        user_df = self._df[self._df["user_id"] == user_key]
        if user_df.empty:
            return []

        records = user_df.to_dict(orient="records")
        return [CourseRow(**record) for record in records]


@lru_cache(maxsize=1)
def get_recommendation_repository() -> RecommendationRepository:
    return RecommendationRepository(data_path=settings.DATA_PATH)
