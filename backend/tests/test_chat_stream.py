"""SSE-эндпоинт чата: результаты и финальный ответ отдельными событиями."""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient

import backend.api.chat as chat_api
from backend.chat.models import ChatMessageResponse, ChatResults
from backend.main import app


class FakeChatService:
    def message(self, payload, *, first_frame=None):
        base = dict(
            session_id=uuid4(),
            message_id=uuid4(),
            pending=False,
            source="rules",
            results=ChatResults(count=1, items=[{"id": 7}]),
        )

        first_frame(
            ChatMessageResponse(
                **base,
                answer="Найдено 1 вариант.",
                answer_source="rules",
            )
        )

        return ChatMessageResponse(
            **base,
            answer="LLM-текст",
            answer_source="llm",
        )


def test_stream_returns_results_before_final_answer(monkeypatch):
    monkeypatch.setattr(chat_api, "_service", FakeChatService())

    with TestClient(app) as client:
        response = client.post(
            "/api/chat/message/stream",
            json={"message": "щиты в ростове"},
        )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    assert "event: results" in response.text
    assert "event: answer" in response.text
    assert response.text.index("event: results") < response.text.index(
        "event: answer"
    )
    assert "LLM-текст" in response.text


def test_stream_reports_service_error_as_event(monkeypatch):
    class BrokenService:
        def message(self, payload, *, first_frame=None):
            raise ValueError("Не удалось распознать запрос")

    monkeypatch.setattr(chat_api, "_service", BrokenService())

    with TestClient(app) as client:
        response = client.post(
            "/api/chat/message/stream",
            json={"message": "???"},
        )

    assert response.status_code == 200
    assert "event: error" in response.text
    assert "Не удалось распознать запрос" in response.text
