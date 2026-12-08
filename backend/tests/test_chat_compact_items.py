"""Компактная проекция карточек чата: без дублей, actions — по полным."""

from __future__ import annotations

from backend.chat import llm
from backend.chat.formatting import compact_chat_item
from backend.chat.models import ChatMessageRequest
from backend.chat.service import ChatService
from backend.chat.store import ChatStore


def _full_item() -> dict:
    return {
        "id": 7,
        "external_id": "100",
        "name": "Западный подъезд, A",
        "title": "Западный подъезд, A",
        "address": "Западный подъезд",
        "city": "Ростов-на-Дону",
        "district": "Ростов-на-Дону",
        "side": "A",
        "type": "Щит",
        "media_type": "Щит",
        "material": "Баннер",
        "light": "Нет",
        "size": "6 X 3 Метр",
        "price": 46000,
        "status": "FREE",
        "load_percent": None,
        "raw_value": None,
        "lat": 47.1754,
        "lng": 39.6413,
        "latitude": 47.1754,
        "longitude": 39.6413,
        "photo": "/storage/photo/card.webp",
        "photo_url": "/storage/photo/large.webp",
        "photo_thumb": "/storage/photo/thumb.webp",
        "photo_large": "/storage/photo/large.webp",
        "map": "/storage/map/large.webp",
        "map_card": "/storage/map/card.webp",
        "map_thumb": "/storage/map/thumb.webp",
        "map_large": "/storage/map/large.webp",
        "monthly": {
            "10": {"price": 46000, "status": "FREE"},
        },
        "monthly_prices": {"10": 46000},
        "monthly_statuses": {"10": "FREE"},
        "monthly_loads": {"10": None},
        "month_texts": {"10": None},
    }


def test_compact_item_drops_duplicates_and_service_fields():
    compact = compact_chat_item(_full_item())

    assert compact["id"] == 7
    assert compact["address"] == "Западный подъезд"
    assert compact["lat"] == 47.1754
    assert compact["lng"] == 39.6413
    assert compact["type"] == "Щит"
    assert compact["monthly_prices"] == {"10": 46000}
    assert compact["monthly_statuses"] == {"10": "FREE"}
    assert compact["month_texts"] == {"10": None}

    # Дубли и служебные поля поиска в чат не уходят.
    for field in (
        "title",
        "name",
        "media_type",
        "external_id",
        "material",
        "light",
        "status",
        "raw_value",
        "latitude",
        "longitude",
        "monthly",
        "monthly_loads",
        "photo",
        "photo_url",
        "map_card",
    ):
        assert field not in compact

    # Карта-оригинал совпадала с map_large — тоже дубль.
    assert "map" not in compact


def test_compact_item_keeps_fallbacks_when_no_large_media():
    item = {
        "id": 8,
        "title": "Без адреса",
        "media_type": "Пиллар",
        "latitude": 47.2,
        "longitude": 39.7,
        "photo_url": "/storage/photo/large.jpg",
        "map_card": "/storage/map/card.jpg",
        "monthly": {"11": {"price": 12000, "status": "FREE"}},
    }

    compact = compact_chat_item(item)

    assert compact["name"] == "Без адреса"
    assert compact["type"] == "Пиллар"
    assert compact["lat"] == 47.2
    assert compact["lng"] == 39.7
    assert compact["photo_url"] == "/storage/photo/large.jpg"
    assert compact["map_card"] == "/storage/map/card.jpg"
    # Старый формат monthly без monthly_prices сохраняем как запасной:
    # фронтенд умеет читать его в чипах месяцев.
    assert "monthly_prices" not in compact
    assert compact["monthly"] == {"11": {"price": 12000, "status": "FREE"}}


def test_stream_first_frame_arrives_before_llm_answer(monkeypatch):
    class FakeBridge:
        def default_year(self):
            return 2026

        def search_rich(self, query):
            return [_full_item()]

    monkeypatch.setenv("ALBION_CHAT_LLM_ENABLED", "true")
    monkeypatch.setenv("ALBION_CHAT_LLM_ANSWER_MAX_ITEMS", "20")
    monkeypatch.setattr(llm, "answer", lambda *args, **kwargs: "LLM-текст")

    frames = []
    response = ChatService(
        bridge=FakeBridge(), store=ChatStore()
    ).message(
        ChatMessageRequest(message="щиты в ростове"),
        first_frame=frames.append,
    )

    assert len(frames) == 1
    assert frames[0].answer_source == "rules"
    assert "LLM-текст" not in frames[0].answer
    assert frames[0].results.items[0]["id"] == 7
    assert response.answer_source == "llm"
    assert response.answer == "LLM-текст"


def test_chat_response_uses_compact_items_but_full_actions(monkeypatch):
    class FakeBridge:
        def default_year(self):
            return 2026

        def search_rich(self, query):
            return [_full_item()]

    monkeypatch.setattr(llm, "answer", lambda *args, **kwargs: None)

    response = ChatService(bridge=FakeBridge(), store=ChatStore()).message(
        ChatMessageRequest(message="щиты в ростове")
    )

    assert response.results.count == 1
    assert response.results.items[0]["id"] == 7
    assert "title" not in response.results.items[0]
    assert "monthly" not in response.results.items[0]
    # actions по-прежнему строятся по полному результату.
    assert response.actions.map["item_ids"] == [7]
