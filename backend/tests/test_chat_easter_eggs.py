"""Пасхалки умного чата: беседа и поиск по сайту."""
from __future__ import annotations

from backend.chat import llm
from backend.chat.models import ChatMessageRequest
from backend.chat.service import ChatService
from backend.chat.store import ChatStore
from backend.services.site_search_service import _format_answer


def _service(monkeypatch) -> ChatService:
    monkeypatch.setattr(
        "backend.chat.service.log_turn",
        lambda **kwargs: None,
    )
    return ChatService(store=ChatStore())


def test_conversation_mode_uses_llm_without_construction_search(monkeypatch):
    service = _service(monkeypatch)
    session = service.store.create()
    called = {}

    def fake_conversation(message: str) -> str:
        called["message"] = message
        return "Обычный ответ нейросети"

    monkeypatch.setattr(llm, "conversation", fake_conversation)

    response = service._message_locked(
        ChatMessageRequest(message="Расскажи шутку", mode="conversation"),
        session,
    )

    assert response.answer == "Обычный ответ нейросети"
    assert response.source == "llm"
    assert response.answer_source == "llm"
    assert response.query is None
    assert response.results.items == []
    assert called["message"] == "Расскажи шутку"


def test_site_mode_uses_site_search(monkeypatch):
    service = _service(monkeypatch)
    session = service.store.create()

    monkeypatch.setattr(
        "backend.services.site_search_service.search_site",
        lambda query: "Найдено на сайте: Технические требования",
    )

    response = service._message_locked(
        ChatMessageRequest(message="технические требования", mode="site"),
        session,
    )

    assert response.answer == "Найдено на сайте: Технические требования"
    assert response.source == "rules"
    assert response.answer_source == "rules"
    assert response.query is None
    assert response.results.items == []


def test_site_search_format_prefers_matching_document():
    answer = _format_answer(
        "технические требования",
        [
            {
                "section": "Новости",
                "title": "Акции",
                "content": "Скидки",
                "excerpt": "Скидки",
                "url": "/novosti/akcii",
            },
            {
                "section": "Технические требования",
                "title": "ТЕХ ТРЕБОВАНИЯ",
                "content": "Макеты, размеры, полиграфия",
                "excerpt": "Макеты, размеры, полиграфия",
                "url": "/informaciya?tab=36",
            },
        ],
    )

    assert answer.startswith(
        "Нашёл по сайту:\n\n1. [Технические требования] ТЕХ ТРЕБОВАНИЯ"
    )
    assert "Акции" not in answer
    assert "/informaciya?tab=36" in answer
