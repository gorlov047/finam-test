from __future__ import annotations

import os
from typing import Any

import streamlit as st

try:
    from frontend.api_client import BackendAPIError, ChatAPIClient
    from frontend.ui_components import render_chat_history, render_header
except ModuleNotFoundError:
    from api_client import BackendAPIError, ChatAPIClient
    from ui_components import render_chat_history, render_header


st.set_page_config(page_title="Course Recommender", page_icon="📚", layout="wide")


def _ensure_state() -> None:
    st.session_state.setdefault("user_id", "")
    st.session_state.setdefault("selected_user_id", "")
    st.session_state.setdefault("chat_started", False)
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("api_base_url", os.getenv("BACKEND_URL", "http://127.0.0.1:8000"))


def _append_message(role: str, text: str, recommendations: list[dict[str, Any]] | None = None) -> None:
    st.session_state.messages.append(
        {
            "role": role,
            "text": text,
            "recommendations": recommendations or [],
        }
    )


def _start_dialog(client: ChatAPIClient, user_id: str) -> None:
    payload = client.start_chat(user_id=user_id)
    st.session_state.user_id = user_id
    st.session_state.chat_started = True
    history = client.get_history(user_id)
    history_messages = history.get("messages", [])
    st.session_state.messages = [
        {
            "role": item.get("role", "assistant"),
            "text": item.get("text", ""),
            "recommendations": [],
        }
        for item in history_messages
    ]
    if not st.session_state.messages:
        _append_message("assistant", payload.get("message", "Диалог начат"), recommendations=[])


def _send_user_message(client: ChatAPIClient, text: str) -> None:
    _append_message("user", text)
    payload = client.send_message(user_id=st.session_state.user_id, message=text)
    _append_message(
        "assistant",
        payload.get("message", ""),
        recommendations=payload.get("recommendations", [])[:3],
    )


def main() -> None:
    _ensure_state()
    render_header()

    with st.sidebar:
        st.markdown("### Настройки")
        st.session_state.api_base_url = st.text_input("Backend URL", value=st.session_state.api_base_url)
        with st.form("start_chat_form", clear_on_submit=False):
            st.text_input("user_id", key="selected_user_id")
            start_clicked = st.form_submit_button("Начать диалог", type="primary", use_container_width=True)

        if start_clicked:
            if not st.session_state.selected_user_id.strip():
                st.error("Введите user_id")
            else:
                client = ChatAPIClient(base_url=st.session_state.api_base_url)
                try:
                    _start_dialog(client, st.session_state.selected_user_id.strip())
                    st.rerun()
                except BackendAPIError as exc:
                    st.error(str(exc))

        if st.session_state.chat_started and st.session_state.user_id:
            st.caption(f"Текущий user_id: {st.session_state.user_id}")

    render_chat_history(st.session_state.messages)

    prompt = st.chat_input("Напишите сообщение ассистенту")
    if prompt:
        if not st.session_state.chat_started or not st.session_state.user_id:
            st.error("Сначала начните диалог")
            return

        client = ChatAPIClient(base_url=st.session_state.api_base_url)
        try:
            _send_user_message(client, prompt.strip())
            st.rerun()
        except BackendAPIError as exc:
            st.error(str(exc))


if __name__ == "__main__":
    main()
