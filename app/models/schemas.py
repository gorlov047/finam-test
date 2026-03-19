from __future__ import annotations

from pydantic import BaseModel, Field


class StartChatRequest(BaseModel):
    user_id: str = Field(min_length=1, description="Client identifier")


class StartChatResponse(BaseModel):
    user_id: str = Field(min_length=1)
    message: str


class ChatMessageRequest(BaseModel):
    user_id: str = Field(min_length=1)
    message: str = Field(min_length=1)


class CourseRecommendation(BaseModel):
    recommended_course: str = Field(min_length=1)
    course_description: str = ""
    probability: float = Field(ge=0, le=100)
    price: float = Field(ge=0)
    discount: float = Field(ge=0, le=100)


class DialogStateSchema(BaseModel):
    user_id: str = Field(min_length=1)
    turn_index: int = Field(ge=0)
    last_user_message: str | None = None
    last_assistant_message: str | None = None


class ChatMessageResponse(BaseModel):
    user_id: str = Field(min_length=1)
    message: str
    recommendations: list[CourseRecommendation] = Field(default_factory=list)
    dialog_state: DialogStateSchema


class ChatHistoryMessage(BaseModel):
    role: str
    text: str
    created_at: str


class ChatHistoryResponse(BaseModel):
    user_id: str = Field(min_length=1)
    messages: list[ChatHistoryMessage] = Field(default_factory=list)
