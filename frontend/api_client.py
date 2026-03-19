from __future__ import annotations

import os
from typing import Any

import requests


class BackendAPIError(RuntimeError):
    pass


class ChatAPIClient:
    def __init__(self, base_url: str | None = None, timeout: int = 15) -> None:
        self.base_url = (base_url or os.getenv("BACKEND_URL", "http://127.0.0.1:8000")).rstrip("/")
        self.timeout = timeout

    def start_chat(self, user_id: str) -> dict[str, Any]:
        return self._request("POST", "/chat/start", json={"user_id": user_id})

    def send_message(self, user_id: str, message: str) -> dict[str, Any]:
        return self._request("POST", "/chat/message", json={"user_id": user_id, "message": message})

    def get_history(self, user_id: str) -> dict[str, Any]:
        return self._request("GET", f"/chat/history/{user_id}")

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/health")

    def _request(self, method: str, path: str, json: dict[str, Any] | None = None) -> dict[str, Any]:
        url = f"{self.base_url}{path}"
        try:
            response = requests.request(method, url, json=json, timeout=self.timeout)
        except requests.RequestException as exc:
            raise BackendAPIError(f"Не удалось подключиться к backend: {exc}") from exc

        if response.status_code >= 400:
            detail: str
            try:
                payload = response.json()
                detail = str(payload.get("detail", payload))
            except Exception:
                detail = response.text[:300]
            raise BackendAPIError(f"HTTP {response.status_code}: {detail}")

        try:
            return response.json()
        except Exception as exc:
            raise BackendAPIError("Некорректный JSON-ответ от backend") from exc
