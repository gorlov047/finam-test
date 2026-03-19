from __future__ import annotations

from app.repositories.chat_repository import ChatRepository


def test_create_session_and_session_exists(tmp_path) -> None:
    db_path = tmp_path / "chat.db"
    repository = ChatRepository(sqlite_path=str(db_path))

    session_id = repository.create_session(user_id="42")

    assert session_id
    assert repository.session_exists(session_id=session_id, user_id="42") is True
    assert repository.session_exists(session_id=session_id, user_id="999") is False


def test_save_and_get_history(tmp_path) -> None:
    db_path = tmp_path / "chat.db"
    repository = ChatRepository(sqlite_path=str(db_path))
    session_id = repository.create_session(user_id="42")

    repository.save_message(session_id=session_id, role="user", text="hello")
    repository.save_message(session_id=session_id, role="assistant", text="hi there")
    history = repository.get_history(session_id=session_id)

    assert len(history) == 2
    assert history[0]["role"] == "user"
    assert history[0]["text"] == "hello"
    assert history[1]["role"] == "assistant"
    assert history[1]["text"] == "hi there"


def test_upsert_and_get_state(tmp_path) -> None:
    db_path = tmp_path / "chat.db"
    repository = ChatRepository(sqlite_path=str(db_path))
    session_id = repository.create_session(user_id="42")

    assert repository.get_state(session_id=session_id) is None

    repository.upsert_state(session_id=session_id, state={"turn_index": 1, "topic": "stocks"})
    assert repository.get_state(session_id=session_id) == {"turn_index": 1, "topic": "stocks"}

    repository.upsert_state(session_id=session_id, state={"turn_index": 2, "topic": "bonds"})
    assert repository.get_state(session_id=session_id) == {"turn_index": 2, "topic": "bonds"}


def test_get_latest_session_returns_existing_user_session(tmp_path) -> None:
    db_path = tmp_path / "chat.db"
    repository = ChatRepository(sqlite_path=str(db_path))

    session_with_history = repository.create_session(user_id="42")
    repository.save_message(session_id=session_with_history, role="user", text="hello")
    same_session = repository.create_session(user_id="42")

    picked = repository.get_latest_session_id_for_user("42")

    assert picked == session_with_history
    assert picked == same_session


def test_create_session_is_singleton_per_user(tmp_path) -> None:
    db_path = tmp_path / "chat.db"
    repository = ChatRepository(sqlite_path=str(db_path))

    session_id_1 = repository.create_session(user_id="42")
    session_id_2 = repository.create_session(user_id="42")

    assert session_id_1 == session_id_2
