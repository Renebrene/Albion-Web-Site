"""Гуманизация чата: приветствия по времени суток, вежливые ответы."""

from __future__ import annotations

from datetime import datetime

from backend.chat.models import ChatMessageRequest
from backend.chat.service import ChatService
from backend.chat.store import ChatStore


def _service(monkeypatch) -> ChatService:
    monkeypatch.setattr("backend.chat.service.log_turn", lambda **kwargs: None)
    return ChatService(store=ChatStore())


def _ask(service: ChatService, message: str, mode: str = "default"):
    session = service.store.create()
    return service._message_locked(ChatMessageRequest(message=message, mode=mode), session)


def test_greeting_depends_on_time_of_day(monkeypatch):
    service = _service(monkeypatch)

    monkeypatch.setattr("backend.chat.etiquette.datetime", _fixed_datetime(9, 15))
    morning = _ask(service, "Привет")
    assert morning.answer.startswith("Доброе утро!")
    assert "рекламные поверхности" in morning.answer
    assert morning.source == "rules"

    monkeypatch.setattr("backend.chat.etiquette.datetime", _fixed_datetime(14, 0))
    day = _ask(service, "здравствуйте")
    assert day.answer.startswith("Добрый день!")

    monkeypatch.setattr("backend.chat.etiquette.datetime", _fixed_datetime(20, 30))
    evening = _ask(service, "добрый вечер")
    assert evening.answer.startswith("Добрый вечер!")

    monkeypatch.setattr("backend.chat.etiquette.datetime", _fixed_datetime(23, 40))
    night = _ask(service, "доброй ночи")
    assert night.answer.startswith("Доброй ночи!")


def test_greeting_works_in_all_modes(monkeypatch):
    service = _service(monkeypatch)
    monkeypatch.setattr("backend.chat.etiquette.datetime", _fixed_datetime(10, 0))

    for mode in ("default", "conversation", "site"):
        response = _ask(service, "Привет", mode=mode)
        assert response.answer.startswith("Доброе утро!")
        assert response.results.items == []


def test_thanks_and_bye_are_polite(monkeypatch):
    service = _service(monkeypatch)

    thanks = _ask(service, "Спасибо большое!")
    assert "Пожалуйста" in thanks.answer
    assert "реклам" in thanks.answer.lower()

    bye = _ask(service, "Пока")
    assert "До связи" in bye.answer


def test_offtopic_identity_steers_back_to_search(monkeypatch):
    service = _service(monkeypatch)

    who = _ask(service, "Кто ты такой?")
    assert "Альбион" in who.answer
    assert "город" in who.answer.lower()
    assert who.results.items == []

    weather = _ask(service, "Какая погода?")
    assert "не помощник" in weather.answer.lower() or "конструкци" in weather.answer.lower()


def test_unrecognized_is_polite(monkeypatch):
    service = _service(monkeypatch)

    # Сообщение не похоже ни на приветствие, ни на поисковый запрос,
    # парсер и LLM ничего не извлекут.
    monkeypatch.setattr(
        "backend.chat.llm.extract",
        lambda text: type("E", (), {"values": {}, "warning": None})(),
    )

    response = _ask(service, "абракадабра йцукен")
    assert "Не совсем понял запрос" in response.answer
    assert "рекламные конструкции" in response.answer.lower()
    assert "Не удалось распознать запрос" not in response.answer
    assert response.results.count == 0


class _FakeDatetime:
    def __init__(self, hour: int, minute: int = 0):
        self._hour = hour
        self._minute = minute

    def now(self, tz=None):  # noqa: ARG002
        return datetime(2026, 12, 15, self._hour, self._minute)


def _fixed_datetime(hour: int, minute: int = 0):
    return _FakeDatetime(hour, minute)
