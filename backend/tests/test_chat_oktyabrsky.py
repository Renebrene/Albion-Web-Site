"""Неоднозначность «Октябрьский район»: Ростов vs область."""

from __future__ import annotations

from backend.chat.models import ChatMessageRequest
from backend.chat.service import ChatService
from backend.chat.store import ChatStore
from engine.query.query import SearchQuery


class _Bridge:
    def default_year(self):
        return 2026

    def search_with_meta(self, query):
        # Возвращаем маркерный результат, чтобы проверить фильтры.
        if (query.city or "") == "ОКТЯБРЬСКИЙ РАЙОН":
            return ([{"id": 1, "type": "Щит", "city": "ОКТЯБРЬСКИЙ РАЙОН", "district": "ОКТЯБРЬСКИЙ РАЙОН", "address": "Поворот на Мелиховку 0 км", "price": 1000, "status": "FREE"}], {})
        if (query.city or "") == "Ростов-на-Дону":
            return ([{"id": 2, "type": "Пиллар", "city": "Ростов-на-Дону", "district": "Ростов-на-Дону", "address": "Буденновский 1", "price": 2000, "status": "FREE"}], {})
        return ([], {})

    def search_rich(self, query):
        return self.search_with_meta(query)[0]


def _svc(parse_query):
    svc = ChatService(bridge=_Bridge(), store=ChatStore())
    svc._parse = lambda text: (parse_query, "rules", [], None)
    svc.store  # noqa
    return svc


def test_billboard_in_oktyabrsky_asks_clarification():
    svc = _svc(SearchQuery(district="октябрьский", media_type="Щит", year=2026))
    session = svc.store.create()

    r = svc._message_locked(
        ChatMessageRequest(message="Щиты в Октябрьском районе"),
        session,
    )

    assert r.pending is True
    assert r.clarification is not None
    assert r.clarification.type == "oktyabrsky_district"
    assert "Ростова-на-Дону" in r.answer
    assert "области" in r.answer.lower()
    values = [o.value for o in r.clarification.options]
    assert "ростов" in values
    assert "область" in values


def test_oktyabrsky_clarification_resolves_to_oblast():
    svc = _svc(SearchQuery(district="октябрьский", media_type="Щит", year=2026))
    session = svc.store.create()
    svc._message_locked(ChatMessageRequest(message="Щиты в Октябрьском районе"), session)

    r = svc._message_locked(ChatMessageRequest(message="область", session_id=session.id), session)

    assert r.pending is False
    assert r.query.city == "ОКТЯБРЬСКИЙ РАЙОН"
    assert r.results.count == 1
    assert r.results.items[0]["city"] == "ОКТЯБРЬСКИЙ РАЙОН"


def test_oktyabrsky_clarification_resolves_to_rostov():
    svc = _svc(SearchQuery(district="октябрьский", media_type="Щит", year=2026))
    session = svc.store.create()
    svc._message_locked(ChatMessageRequest(message="Щиты в Октябрьском районе"), session)

    r = svc._message_locked(ChatMessageRequest(message="Ростов-на-Дону", session_id=session.id), session)

    assert r.pending is False
    assert r.query.city == "Ростов-на-Дону"
    assert r.query.district is None


def test_non_billboard_in_oktyabrsky_means_rostov():
    svc = _svc(SearchQuery(district="октябрьский", media_type="Пиллар", year=2026))
    session = svc.store.create()

    r = svc._message_locked(
        ChatMessageRequest(message="Найди пиллары в Октябрьском районе"),
        session,
    )

    assert r.pending is False
    assert r.query.city == "Ростов-на-Дону"
    assert r.query.district is None
    assert r.results.count == 1
    assert any("Октябрьский район" in w for w in r.warnings)


def test_videoekran_in_oktyabrsky_means_rostov():
    svc = _svc(SearchQuery(district="октябрьский", media_type="Видеоэкран", year=2026))
    session = svc.store.create()

    r = svc._message_locked(
        ChatMessageRequest(message="видеоэкраны в Октябрьском районе"),
        session,
    )

    assert r.pending is False
    assert r.query.city == "Ростов-на-Дону"


def test_oktyabrsky_with_explicit_city_no_clarification():
    # Если пользователь уже указал "в Ростове" — не спрашиваем.
    svc = _svc(SearchQuery(city="Ростов-на-Дону", district="октябрьский", media_type="Щит", year=2026))
    session = svc.store.create()

    r = svc._message_locked(
        ChatMessageRequest(message="Щиты в Октябрьском районе Ростова"),
        session,
    )

    assert r.pending is False
    assert r.clarification is None or r.clarification.type != "oktyabrsky_district"
