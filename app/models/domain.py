from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class CourseRow(BaseModel):
    user_id: str = Field(min_length=1)
    recommended_course: str = Field(min_length=1)
    course_description: str = ""
    probability: float = Field(ge=0, le=100)
    price: float = Field(ge=0)
    discount: float = Field(ge=0, le=100)


class ParsedIntent(BaseModel):
    topic_query: str | None = None
    price_pref: str | None = Field(default=None, pattern=r"^(cheap|expensive)$")
    discount_only: bool = False
    complexity_pref: str | None = Field(default=None, pattern=r"^(simpler|advanced)$")
    followup_type: str | None = Field(default=None, pattern=r"^(more_options)$")
    fallback_to_top_probability: bool = True
    budget_signal: str | None = Field(default=None, pattern=r"^(cheap|expensive)$")
    complexity_signal: str | None = Field(default=None, pattern=r"^(simpler|advanced)$")
    explicit_discount_only: bool | None = None

    @model_validator(mode="after")
    def sync_legacy_fields(self) -> "ParsedIntent":
        if self.price_pref is None and self.budget_signal is not None:
            self.price_pref = self.budget_signal
        if self.complexity_pref is None and self.complexity_signal is not None:
            self.complexity_pref = self.complexity_signal
        if not self.discount_only and self.explicit_discount_only is True:
            self.discount_only = True

        self.budget_signal = self.price_pref
        self.complexity_signal = self.complexity_pref
        self.explicit_discount_only = self.discount_only
        return self
