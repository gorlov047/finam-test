from __future__ import annotations

import re
from functools import lru_cache

import pymorphy3


RUSSIAN_STOP_WORDS = {
    "и",
    "в",
    "во",
    "не",
    "что",
    "он",
    "на",
    "я",
    "с",
    "со",
    "как",
    "а",
    "то",
    "все",
    "она",
    "так",
    "его",
    "но",
    "да",
    "ты",
    "к",
    "у",
    "же",
    "вы",
    "за",
    "бы",
    "по",
    "только",
    "ее",
    "мне",
    "было",
    "вот",
    "от",
    "меня",
    "еще",
    "нет",
    "о",
    "из",
    "ему",
    "теперь",
    "когда",
    "даже",
    "ну",
    "вдруг",
    "ли",
    "если",
    "уже",
    "или",
    "ни",
    "быть",
    "был",
    "него",
    "до",
    "вас",
    "нибудь",
    "опять",
    "уж",
    "вам",
    "ведь",
    "там",
    "потом",
    "себя",
    "ничего",
    "ей",
    "может",
    "они",
    "тут",
    "где",
    "есть",
    "надо",
    "ней",
    "для",
    "мы",
    "тебя",
    "их",
    "чем",
    "была",
    "сам",
    "чтоб",
    "без",
    "будто",
    "чего",
    "раз",
    "тоже",
    "себе",
    "под",
    "будет",
    "ж",
    "тогда",
    "кто",
    "этот",
}


class TextPreprocessor:
    TOKEN_PATTERN = re.compile(r"[a-zа-яё0-9]+", flags=re.IGNORECASE)

    def __init__(self, stop_words: set[str] | None = None) -> None:
        self._stop_words = stop_words or RUSSIAN_STOP_WORDS
        self._morph = pymorphy3.MorphAnalyzer()

    @lru_cache(maxsize=100_000)
    def _lemmatize(self, token: str) -> str:
        parsed = self._morph.parse(token)
        if not parsed:
            return token
        return parsed[0].normal_form

    def preprocess(self, text: str) -> list[str]:
        lowered = text.lower()
        raw_tokens = self.TOKEN_PATTERN.findall(lowered)
        tokens: list[str] = []
        for token in raw_tokens:
            if token in self._stop_words:
                continue
            lemma = self._lemmatize(token)
            if lemma and lemma not in self._stop_words:
                tokens.append(lemma)
        return tokens
