from __future__ import annotations

from app.services.intent_parser import IntentParser


def test_intent_parser_default_intent() -> None:
    parser = IntentParser()

    intent = parser.parse(message="привет")

    assert intent.price_pref is None
    assert intent.discount_only is False
    assert intent.topic_query is None
    assert intent.complexity_pref is None


def test_intent_parser_handles_expensive_phrase_and_keeps_topic_from_state() -> None:
    parser = IntentParser()

    intent = parser.parse(
        message="дорого",
        dialog_state={"topic_query": "акция"},
        history=[],
    )

    assert intent.price_pref == "cheap"
    assert intent.topic_query == "акция"


def test_intent_parser_handles_discount_phrase() -> None:
    parser = IntentParser()

    intent = parser.parse(message="хочу что-то со скидкой")

    assert intent.discount_only is True


def test_intent_parser_handles_topic_phrase() -> None:
    parser = IntentParser()

    intent = parser.parse(message="курс по акциям")

    assert intent.topic_query == "акция"


def test_intent_parser_handles_simpler_phrase() -> None:
    parser = IntentParser()

    intent = parser.parse(message="что попроще")

    assert intent.complexity_pref == "simpler"
