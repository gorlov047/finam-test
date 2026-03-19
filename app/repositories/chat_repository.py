from __future__ import annotations

import json
import sqlite3
from functools import lru_cache
from pathlib import Path
from uuid import uuid4

from app.core.config import settings


class ChatRepository:
    def __init__(self, sqlite_path: str) -> None:
        self.sqlite_path = Path(sqlite_path)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.sqlite_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON;")
        return connection

    def _init_db(self) -> None:
        self.sqlite_path.parent.mkdir(parents=True, exist_ok=True)

        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS chat_sessions (
                    session_id TEXT PRIMARY KEY,
                    user_id TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (datetime('now'))
                );

                CREATE TABLE IF NOT EXISTS chat_messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    text TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (datetime('now')),
                    FOREIGN KEY (session_id) REFERENCES chat_sessions(session_id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS dialog_state (
                    session_id TEXT PRIMARY KEY,
                    state_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                    FOREIGN KEY (session_id) REFERENCES chat_sessions(session_id) ON DELETE CASCADE
                );
                """
            )

    def create_session(self, user_id: str) -> str:
        user_key = str(user_id).strip()

        existing_session_id = self.get_latest_session_id_for_user(user_key)
        if existing_session_id is not None:
            return existing_session_id

        session_id = uuid4().hex
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO chat_sessions (session_id, user_id) VALUES (?, ?);",
                (session_id, user_key),
            )
        return session_id

    def save_message(self, session_id: str, role: str, text: str) -> None:
        with self._connect() as connection:
            connection.execute(
                "INSERT INTO chat_messages (session_id, role, text) VALUES (?, ?, ?);",
                (session_id, role, text),
            )

    def get_history(self, session_id: str) -> list[dict[str, str]]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT role, text, created_at
                FROM chat_messages
                WHERE session_id = ?
                ORDER BY id ASC;
                """,
                (session_id,),
            ).fetchall()

        return [
            {
                "role": str(row["role"]),
                "text": str(row["text"]),
                "created_at": str(row["created_at"]),
            }
            for row in rows
        ]

    def get_state(self, session_id: str) -> dict | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT state_json FROM dialog_state WHERE session_id = ?;",
                (session_id,),
            ).fetchone()
        if row is None:
            return None
        return json.loads(row["state_json"])

    def upsert_state(self, session_id: str, state: dict) -> None:
        payload = json.dumps(state, ensure_ascii=False)
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO dialog_state (session_id, state_json, updated_at)
                VALUES (?, ?, datetime('now'))
                ON CONFLICT(session_id) DO UPDATE SET
                    state_json = excluded.state_json,
                    updated_at = datetime('now');
                """,
                (session_id, payload),
            )

    def session_exists(self, session_id: str, user_id: str) -> bool:
        user_key = str(user_id).strip()
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT 1
                FROM chat_sessions
                WHERE session_id = ? AND user_id = ?
                LIMIT 1;
                """,
                (session_id, user_key),
            ).fetchone()
        return row is not None

    def get_session_user_id(self, session_id: str) -> str | None:
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT user_id
                FROM chat_sessions
                WHERE session_id = ?
                LIMIT 1;
                """,
                (session_id,),
            ).fetchone()
        if row is None:
            return None
        return str(row["user_id"])

    def get_latest_session_id_for_user(self, user_id: str) -> str | None:
        user_key = str(user_id).strip()
        with self._connect() as connection:
            row = connection.execute(
                """
                SELECT cs.session_id
                FROM chat_sessions cs
                LEFT JOIN chat_messages cm ON cm.session_id = cs.session_id
                WHERE cs.user_id = ?
                GROUP BY cs.session_id, cs.created_at
                ORDER BY
                    COUNT(cm.id) DESC,
                    datetime(cs.created_at) DESC,
                    cs.rowid DESC
                LIMIT 1;
                """,
                (user_key,),
            ).fetchone()
        if row is None:
            return None
        return str(row["session_id"])


@lru_cache(maxsize=1)
def get_chat_repository() -> ChatRepository:
    return ChatRepository(sqlite_path=settings.SQLITE_PATH)
