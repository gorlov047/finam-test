from __future__ import annotations

from typing import Any

import streamlit as st


def render_header() -> None:
    st.markdown(
        """
        <style>
            .app-title { font-size: 1.7rem; font-weight: 700; margin-bottom: 0.25rem; }
            .app-subtitle { color: #4a5568; margin-bottom: 1rem; }
            .course-card {
                border: 1px solid #d1d5db;
                border-radius: 12px;
                padding: 12px;
                margin-bottom: 10px;
                background: linear-gradient(180deg, #ffffff 0%, #f8fafc 100%);
            }
            .course-title { font-size: 1.0rem; font-weight: 600; margin-bottom: 6px; }
            .course-meta { color: #374151; font-size: 0.9rem; }
        </style>
        <div class="app-title">Course Recommender Assistant</div>
        <div class="app-subtitle">Персональные weekly-рекомендации по user_id</div>
        """,
        unsafe_allow_html=True,
    )


def render_chat_history(messages: list[dict[str, Any]]) -> None:
    for message in messages:
        role = message.get("role", "assistant")
        text = str(message.get("text", ""))
        with st.chat_message("assistant" if role == "assistant" else "user"):
            st.write(text)
            if role == "assistant":
                recommendations = message.get("recommendations") or []
                if recommendations:
                    render_course_cards(recommendations)


def render_course_cards(courses: list[dict[str, Any]]) -> None:
    for idx, course in enumerate(courses[:3], start=1):
        title = str(course.get("recommended_course", "Курс"))
        description = str(course.get("course_description", ""))
        probability = float(course.get("probability", 0))
        price = float(course.get("price", 0))
        discount = float(course.get("discount", 0))

        st.markdown(
            (
                f"<div class=\"course-card\">"
                f"<div class=\"course-title\">{idx}. {title}</div>"
                f"<div class=\"course-meta\">Цена: {int(price)} ₽ | Скидка: {int(discount)}% | Вероятность: {int(probability)}%</div>"
                f"<div>{description}</div>"
                f"</div>"
            ),
            unsafe_allow_html=True,
        )
