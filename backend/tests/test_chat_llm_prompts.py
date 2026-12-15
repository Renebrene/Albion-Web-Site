"""Промпты LLM: относительные периоды, трассы, тон и следующий шаг."""

from __future__ import annotations

from datetime import date

from backend.chat import llm
from backend.chat.query_validation import validate_llm_entities
from backend.chat.service import ChatService
from backend.chat.store import ChatStore
from engine.dictionary.synonym_dictionary import SynonymDictionary
from engine.query.query import SearchQuery


def _enable(monkeypatch):
    monkeypatch.setenv("ALBION_CHAT_LLM_ENABLED", "true")
    monkeypatch.setenv("ALBION_CHAT_LLM_ANSWERS", "true")
    monkeypatch.setattr(llm, "_acquire", lambda stage="extract": True)
    monkeypatch.setattr(llm._semaphores["extract"], "release", lambda: None)
    monkeypatch.setattr(llm._semaphores["answer"], "release", lambda: None)


def _capture_complete(monkeypatch, reply: str):
    captured = {}

    def fake_complete(messages, **kwargs):
        captured["messages"] = messages
        captured["kwargs"] = kwargs
        return reply

    monkeypatch.setattr(llm, "_complete", fake_complete)
    return captured


def test_extract_prompt_knows_relative_periods_and_highways(monkeypatch):
    _enable(monkeypatch)
    captured = _capture_complete(monkeypatch, "{}")

    llm.extract("трасса Ростов Новочеркасск, в следующем месяце")

    system = captured["messages"][0]["content"]
    today = date.today()
    assert today.isoformat() in system
    assert "в следующем месяце" in system
    assert "сейчас свободно" in system
    assert 'city="ТРАССА М4"' in system
    assert 'city="МЯСНИКОВСКИЙ РАЙОН"' in system
    assert "не про поиск конструкций" in system


def test_answer_prompt_sets_tone_and_next_step(monkeypatch):
    _enable(monkeypatch)
    captured = _capture_complete(monkeypatch, "Щит на Ленина свободен в январе.")

    items = [
        {
            "id": 1,
            "type": "Щит",
            "city": "Ростов-на-Дону",
            "address": "Ленина пр-кт 1",
            "side": "A",
            "size": "6 X 3 Метр",
            "price": 15400,
            "status": "FREE",
            "month_texts": {1: "Свободно"},
        }
    ]
    result = llm.answer(
        "свободные щиты в Ростове на январь",
        SearchQuery(city="Ростов-на-Дону", media_type="Щит", month=1, year=2026),
        items,
        total=1,
    )

    system = captured["messages"][0]["content"]
    assert "без канцелярита" in system
    assert "следующий шаг" in system
    assert "контакты, скидки и даты" in system
    assert result.startswith("Найдено 1 вариант.")


def test_conversation_prompt_steers_to_search(monkeypatch):
    _enable(monkeypatch)
    captured = _capture_complete(monkeypatch, "Ответ беседы")

    llm.conversation("Расскажи про Альбион")

    system = captured["messages"][0]["content"]
    assert "город, тип и месяц" in system


def test_string_null_entities_are_dropped():
    clean, _warnings = validate_llm_entities(
        {"city": "null", "media_type": "null", "address": "None", "sort_by": "null"},
        SynonymDictionary(),
    )

    assert clean == {}


class _FakeBridge:
    def default_year(self):
        return 2026

    def search_rich(self, query):
        return []


def test_llm_path_normalizes_highway(monkeypatch):
    _enable(monkeypatch)
    service = ChatService(bridge=_FakeBridge(), store=ChatStore())

    def _raising_parse(text):
        raise ValueError("не распознан")

    service.parser.parse = _raising_parse
    monkeypatch.setattr(
        llm,
        "extract",
        lambda text: llm.EntityExtraction({"city": "Новочеркасск", "media_type": "Щит"}),
    )

    query, source, _warnings, _clarification = service._parse("Трасса Ростов Новочеркасск")

    assert source == "llm"
    assert query.city == "ТРАССА М4"
    assert query.media_type == "Щит"
