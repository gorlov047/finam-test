from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from app.repositories.chat_repository import ChatRepository
from app.repositories.recommendation_repository import RecommendationRepository
from app.services.bm25_search import BM25SearchService
from app.services.dialog_service import DialogService, get_dialog_service
from app.services.intent_parser import IntentParser
from app.services.ranker import Ranker
from app.services.response_generator import ResponseGenerator


def _build_dialog_service(tmp_path) -> DialogService:
    csv_path = tmp_path / "recommendations.csv"
    csv_path.write_text(
        "\n".join(
            [
                "user_id,recommended_course,course_description,probability,price,discount",
                "1,Курс по акциям,Базовый курс для начинающих по акциям,95,10000,10%",
                "1,Курс по облигациям,Надежные инструменты для консервативных инвесторов,85,9000,20%",
                "2,Курс по трейдингу,Продвинутые стратегии активной торговли,90,30000,5%",
            ]
        ),
        encoding="utf-8",
    )

    recommendation_repository = RecommendationRepository(data_path=str(csv_path))
    chat_repository = ChatRepository(sqlite_path=str(tmp_path / "chat.db"))
    return DialogService(
        chat_repository=chat_repository,
        recommendation_repository=recommendation_repository,
        intent_parser=IntentParser(),
        bm25_search=BM25SearchService(recommendation_repository=recommendation_repository),
        ranker=Ranker(),
        response_generator=ResponseGenerator(llm_client=None),
    )


def test_api_start_message_history(tmp_path) -> None:
    dialog_service = _build_dialog_service(tmp_path)
    app.dependency_overrides[get_dialog_service] = lambda: dialog_service

    with TestClient(app) as client:
        start_response = client.post("/chat/start", json={"user_id": "1"})
        assert start_response.status_code == 200
        assert start_response.json()["user_id"] == "1"

        message_response = client.post(
            "/chat/message",
            json={"user_id": "1", "message": "курс по акциям"},
        )
        assert message_response.status_code == 200
        payload = message_response.json()
        assert payload["user_id"] == "1"
        assert payload["recommendations"]

        history_response = client.get("/chat/history/1")
        assert history_response.status_code == 200
        history_payload = history_response.json()
        assert history_payload["user_id"] == "1"
        assert len(history_payload["messages"]) == 2
        assert history_payload["messages"][0]["role"] == "user"
        assert history_payload["messages"][1]["role"] == "assistant"

    app.dependency_overrides.clear()


def test_api_start_reuses_last_session_for_same_user(tmp_path) -> None:
    dialog_service = _build_dialog_service(tmp_path)
    app.dependency_overrides[get_dialog_service] = lambda: dialog_service

    with TestClient(app) as client:
        start_response_1 = client.post("/chat/start", json={"user_id": "1"})
        assert start_response_1.status_code == 200
        assert start_response_1.json()["user_id"] == "1"

        message_response = client.post(
            "/chat/message",
            json={"user_id": "1", "message": "курс по акциям"},
        )
        assert message_response.status_code == 200

        client.post("/chat/start", json={"user_id": "2"})

        start_response_2 = client.post("/chat/start", json={"user_id": "1"})
        assert start_response_2.status_code == 200
        assert start_response_2.json()["user_id"] == "1"

        history_response = client.get("/chat/history/1")
        assert history_response.status_code == 200
        history_payload = history_response.json()
        assert len(history_payload["messages"]) == 2

    app.dependency_overrides.clear()
