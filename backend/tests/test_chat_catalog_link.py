"""Ссылка на отфильтрованный каталог при пустой выборке чата."""

from __future__ import annotations

from urllib.parse import parse_qs, urlsplit

from backend.chat.formatting import catalog_url, format_answer
from backend.chat.models import ChatMessageRequest, ChatSuggestion
from backend.chat.service import ChatService
from backend.chat.store import ChatStore
from engine.query.query import SearchQuery


def _params(url: str) -> dict[str, list[str]]:
    return parse_qs(urlsplit(url).query)


def test_catalog_url_includes_city_type_and_month_for_catalog_year():
    query = SearchQuery(
        city="Ростов-на-Дону", media_type="Щит", month=1, year=2026, availability="FREE"
    )

    url = catalog_url(query, catalog_year=2026)
    params = _params(url)

    assert url.startswith("/vozmozhnosti?")
    assert params["city"] == ["Ростов-на-Дону"]
    assert params["type"] == ["Щит"]
    assert params["months"] == ["Январь"]
    assert params["mode"] == ["list"]


def test_catalog_url_omits_month_for_future_year():
    query = SearchQuery(
        city="Ростов-на-Дону", media_type="Щит", month=1, year=2027, availability="FREE"
    )

    params = _params(catalog_url(query, catalog_year=2026))

    assert "months" not in params
    assert params["city"] == ["Ростов-на-Дону"]
    assert params["type"] == ["Щит"]


def test_catalog_url_applies_canonical_city_override():
    query = SearchQuery(city="Новочеркасск", media_type="Щит", year=2026)

    params = _params(catalog_url(query, catalog_year=2026, city="НОВОЧЕРКАССК"))

    assert params["city"] == ["НОВОЧЕРКАССК"]


def test_catalog_url_uses_address_for_district_without_city():
    query = SearchQuery(district="октябрьский", media_type="Пиллар", year=2026)

    params = _params(catalog_url(query, catalog_year=2026))

    assert "city" not in params
    assert params["address"] == ["октябрьский"]
    assert params["type"] == ["Пиллар"]


def test_format_answer_zero_result_appends_catalog_link():
    query = SearchQuery(city="Ростов-на-Дону", media_type="Щит", month=1, year=2027, availability="FREE")

    answer = format_answer(query, [], total=0, catalog_year=2026)

    assert "ничего не найдено за январь 2027" in answer
    assert "/vozmozhnosti?" in answer
    assert "city=" in answer
    # Месяц будущего года в фильтр не кладём.
    assert "months=" not in answer


class _EmptyBridge:
    def default_year(self):
        return 2026

    def search_rich(self, query):
        return []

    def search_with_meta(self, query):
        return [], {}


def test_service_zero_result_with_suggestions_appends_catalog_link(monkeypatch):
    service = ChatService(bridge=_EmptyBridge(), store=ChatStore())
    service._parse = lambda text: (
        SearchQuery(city="Ростов-на-Дону", media_type="Щит", month=1, year=2027, availability="FREE"),
        "rules",
        [],
        None,
    )
    service._suggestions = lambda query, items: [
        ChatSuggestion(type="similar", title="Похожие", items=[])
    ]

    session = service.store.create()
    response = service._message_locked(
        ChatMessageRequest(message="свободные щиты в Ростове в следующем месяце"),
        session,
    )

    assert response.results.count == 0
    assert "Смотреть по этим условиям в каталоге:" in response.answer
    raw_url = "/vozmozhnosti?" + response.answer.rsplit("/vozmozhnosti?", 1)[-1].split()[0]
    params = _params(raw_url)
    assert params["city"] == ["Ростов-на-Дону"]
    assert params["type"] == ["Щит"]
    assert "months" not in params
