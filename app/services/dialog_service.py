from __future__ import annotations

from functools import lru_cache

from app.models.domain import CourseRow
from app.models.schemas import (
    ChatHistoryMessage,
    ChatHistoryResponse,
    ChatMessageResponse,
    CourseRecommendation,
    DialogStateSchema,
    StartChatResponse,
)
from app.repositories.chat_repository import ChatRepository, get_chat_repository
from app.repositories.recommendation_repository import RecommendationRepository, get_recommendation_repository
from app.services.bm25_search import BM25SearchService
from app.services.intent_parser import IntentParser
from app.services.llm_client import create_llm_client
from app.services.ranker import Ranker, RankedCourse
from app.services.response_generator import ResponseGenerator


class UnknownUserError(RuntimeError):
    pass


class SessionNotFoundError(RuntimeError):
    pass


class InvalidRequestError(RuntimeError):
    pass


class DialogService:
    def __init__(
        self,
        chat_repository: ChatRepository,
        recommendation_repository: RecommendationRepository,
        intent_parser: IntentParser | None = None,
        bm25_search: BM25SearchService | None = None,
        ranker: Ranker | None = None,
        response_generator: ResponseGenerator | None = None,
    ) -> None:
        self._chat_repository = chat_repository
        self._recommendation_repository = recommendation_repository
        self._intent_parser = intent_parser or IntentParser()
        self._bm25_search = bm25_search or BM25SearchService(recommendation_repository=recommendation_repository)
        self._ranker = ranker or Ranker()
        self._response_generator = response_generator or ResponseGenerator(llm_client=create_llm_client())

    def start_chat(self, user_id: str) -> StartChatResponse:
        user_key = str(user_id).strip()
        if not user_key or not self._recommendation_repository.user_exists(user_key):
            raise UnknownUserError("Unknown user_id")

        session_id = self._chat_repository.get_latest_session_id_for_user(user_key)
        if session_id is None:
            session_id = self._chat_repository.create_session(user_key)
            state = {
                "user_id": user_key,
                "session_id": session_id,
                "turn_index": 0,
                "last_user_message": None,
                "last_assistant_message": None,
                "topic_query": None,
            }
            self._chat_repository.upsert_state(session_id=session_id, state=state)
            message = "Диалог начат. Готов подобрать курсы по вашим weekly-рекомендациям."
        else:
            message = "Возобновил предыдущий диалог по этому user_id."

        return StartChatResponse(
            user_id=user_key,
            message=message,
        )

    def handle_message(self, user_id: str, message: str) -> ChatMessageResponse:
        user_key = str(user_id).strip()
        message_text = str(message).strip()
        if not user_key:
            raise InvalidRequestError("user_id is required")
        if not message_text:
            raise InvalidRequestError("message is required")

        if not self._recommendation_repository.user_exists(user_key):
            raise UnknownUserError("Unknown user_id")

        session_key = self._chat_repository.create_session(user_key)

        history = self._chat_repository.get_history(session_key)
        state = self._chat_repository.get_state(session_key) or {
            "user_id": user_key,
            "session_id": session_key,
            "turn_index": 0,
            "last_user_message": None,
            "last_assistant_message": None,
            "topic_query": None,
        }

        weekly_courses = self._recommendation_repository.get_user_recommendations(user_key)
        if not weekly_courses:
            raise UnknownUserError("No weekly recommendations for user")

        intent = self._intent_parser.parse(
            message=message_text,
            dialog_state=state,
            history=history[-5:],
        )

        bm25_scores = self._build_bm25_index_scores(
            user_id=user_key,
            courses=weekly_courses,
            topic_query=intent.topic_query,
        )
        ranked = self._ranker.rank(courses=weekly_courses, intent=intent, bm25_scores=bm25_scores, top_n=3)

        generated = self._response_generator.generate(user_message=message_text, ranked_courses=ranked)

        self._chat_repository.save_message(session_id=session_key, role="user", text=message_text)
        self._chat_repository.save_message(session_id=session_key, role="assistant", text=generated.message)

        new_state = {
            "user_id": user_key,
            "session_id": session_key,
            "turn_index": int(state.get("turn_index", 0)) + 1,
            "last_user_message": message_text,
            "last_assistant_message": generated.message,
            "topic_query": intent.topic_query or state.get("topic_query"),
            "price_pref": intent.price_pref,
            "discount_only": intent.discount_only,
            "complexity_pref": intent.complexity_pref,
            "followup_type": intent.followup_type,
            "last_rank_profile": ranked[0].profile if ranked else "default",
        }
        self._chat_repository.upsert_state(session_id=session_key, state=new_state)

        dialog_state = DialogStateSchema(
            user_id=user_key,
            turn_index=int(new_state["turn_index"]),
            last_user_message=new_state["last_user_message"],
            last_assistant_message=new_state["last_assistant_message"],
        )
        recommendations = [self._to_course_recommendation(item) for item in generated.ranked_courses]
        return ChatMessageResponse(
            user_id=user_key,
            message=generated.message,
            recommendations=recommendations,
            dialog_state=dialog_state,
        )

    def get_history(self, user_id: str) -> ChatHistoryResponse:
        user_key = str(user_id).strip()
        if not user_key:
            raise InvalidRequestError("user_id is required")
        if not self._recommendation_repository.user_exists(user_key):
            raise UnknownUserError("Unknown user_id")

        session_key = self._chat_repository.get_latest_session_id_for_user(user_key)
        if session_key is None:
            return ChatHistoryResponse(user_id=user_key, messages=[])

        history_rows = self._chat_repository.get_history(session_key)
        messages = [
            ChatHistoryMessage(
                role=row["role"],
                text=row["text"],
                created_at=row["created_at"],
            )
            for row in history_rows
        ]
        return ChatHistoryResponse(user_id=user_key, messages=messages)

    def _build_bm25_index_scores(
        self,
        user_id: str,
        courses: list[CourseRow],
        topic_query: str | None,
    ) -> dict[int, float]:
        if not topic_query:
            return {}

        results = self._bm25_search.search_with_scores(user_id=user_id, query=topic_query, top_k=len(courses))
        score_by_key: dict[tuple[str, str, float, float, float], float] = {}
        for course, score in results:
            key = self._course_key(course)
            if key not in score_by_key or score > score_by_key[key]:
                score_by_key[key] = score

        bm25_scores: dict[int, float] = {}
        for idx, course in enumerate(courses):
            bm25_scores[idx] = float(score_by_key.get(self._course_key(course), 0.0))
        return bm25_scores

    @staticmethod
    def _course_key(course: CourseRow) -> tuple[str, str, float, float, float]:
        return (
            course.recommended_course,
            course.course_description,
            float(course.probability),
            float(course.price),
            float(course.discount),
        )

    @staticmethod
    def _to_course_recommendation(item: RankedCourse) -> CourseRecommendation:
        course = item.course
        return CourseRecommendation(
            recommended_course=course.recommended_course,
            course_description=course.course_description,
            probability=course.probability,
            price=course.price,
            discount=course.discount,
        )


@lru_cache(maxsize=1)
def get_dialog_service() -> DialogService:
    recommendation_repository = get_recommendation_repository()
    return DialogService(
        chat_repository=get_chat_repository(),
        recommendation_repository=recommendation_repository,
        intent_parser=IntentParser(),
        bm25_search=BM25SearchService(recommendation_repository=recommendation_repository),
        ranker=Ranker(),
        response_generator=ResponseGenerator(llm_client=create_llm_client()),
    )
