"""Простой поиск по опубликованному содержимому сайта."""
from __future__ import annotations

import json
import re
from typing import Any

from backend.services.data_service import get_connection


_TAG_RE = re.compile(r"<[^>]+>")
_SPACE_RE = re.compile(r"\s+")
_TOKEN_RE = re.compile(r"[а-яёa-z0-9][а-яёa-z0-9-]*", re.IGNORECASE)


def _plain(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        raw = json.dumps(value, ensure_ascii=False)
    else:
        raw = str(value)
    raw = _TAG_RE.sub(" ", raw)
    raw = raw.replace("&nbsp;", " ").replace("&amp;", "&")
    return _SPACE_RE.sub(" ", raw).strip()


def _norm(value: str) -> str:
    return _SPACE_RE.sub(" ", (value or "").casefold().replace("ё", "е")).strip()


def _snippet(text: str, query: str, *, size: int = 220) -> str:
    plain = _plain(text)
    if len(plain) <= size:
        return plain

    norm = _norm(plain)
    needle = _norm(query)
    pos = norm.find(needle) if needle else -1

    if pos < 0:
        tokens = _query_tokens(query)
        positions = [norm.find(token) for token in tokens if norm.find(token) >= 0]
        pos = min(positions) if positions else -1

    if pos < 0:
        return plain[: size - 1].rstrip() + "…"

    start = max(0, pos - size // 3)
    end = min(len(plain), start + size)
    chunk = plain[start:end].strip()
    return ("…" if start else "") + chunk + ("…" if end < len(plain) else "")


def _query_tokens(query: str) -> list[str]:
    return [
        token.casefold().replace("ё", "е")
        for token in _TOKEN_RE.findall(query or "")
        if len(token) >= 2
    ]


def _score(doc: dict[str, str], query: str) -> int:
    title = _norm(doc.get("title", ""))
    body = _norm(doc.get("content", ""))
    haystack = f"{title}\n{body}"
    phrase = _norm(query)
    tokens = _query_tokens(query)
    score = 0

    if not phrase:
        return 0

    if phrase in title:
        score += 30
    elif phrase in body:
        score += 12

    for token in tokens:
        if token in title:
            score += 6
        if token in body:
            score += 2

    # Пользователи часто пишут «технические требования», в меню — «ТЕХ ТРЕБОВАНИЯ».
    if any(token.startswith("требован") for token in tokens) and "треб" in haystack:
        score += 4
    if any(token.startswith("тех") for token in tokens) and "тех" in haystack:
        score += 2

    return score


def _format_answer(query: str, docs: list[dict[str, str]], *, limit: int = 10) -> str:
    scored = [(score, index, doc) for index, doc in enumerate(docs) if (score := _score(doc, query)) > 0]
    scored.sort(key=lambda entry: (-entry[0], entry[1]))
    picked = [doc for _score_value, _index, doc in scored[:limit]]

    if not picked:
        return "По сайту ничего не нашлось. Попробуйте другое название, слово или раздел."

    lines = ["Нашёл по сайту:"]
    for index, doc in enumerate(picked, start=1):
        title = doc.get("title") or "Без названия"
        section = doc.get("section") or "Сайт"
        url = doc.get("url") or "/"
        excerpt_source = doc.get("excerpt") or doc.get("content") or ""
        excerpt = _snippet(excerpt_source, query)
        lines.append(f"\n{index}. [{section}] {title}\n{excerpt}\n{url}")

    return "\n".join(lines)


def search_site(query: str, *, limit: int = 10) -> str:
    """Искать в новостях, информации, страницах, главной и меню сайта."""
    query = (query or "").strip()
    if not query:
        return "Уточните, что найти на сайте: новости, технические требования, контакты или другой раздел."

    docs: list[dict[str, str]] = []

    with get_connection() as conn:
        # Новости
        for slug, title, excerpt, content in conn.execute(
            """
            SELECT slug, title, excerpt, content
            FROM news
            WHERE is_published = TRUE
            ORDER BY published_at DESC NULLS LAST, id DESC
            """
        ).fetchall():
            docs.append({
                "section": "Новости",
                "title": _plain(title),
                "content": _plain(f"{excerpt or ''}\n{content or ''}"),
                "excerpt": _plain(excerpt or content or ""),
                "url": f"/novosti/{slug}",
            })

        # Закладки «Информация» (в т.ч. ТЕХ ТРЕБОВАНИЯ)
        for tab_id, title, kind, content in conn.execute(
            """
            SELECT id, title, kind, content
            FROM info_tabs
            WHERE is_active = TRUE
            ORDER BY sort_order, id
            """
        ).fetchall():
            title_text = _plain(title)
            upper_title = title_text.upper()
            section = "Технические требования" if "ТРЕБ" in upper_title else "Информация"
            docs.append({
                "section": section,
                "title": title_text,
                "content": _plain(content),
                "excerpt": _plain(content),
                "url": f"/informaciya?tab={tab_id}",
            })

        page_rows = conn.execute(
            """
            SELECT id, slug, title, seo_title, seo_description
            FROM pages
            WHERE is_published = TRUE
            ORDER BY menu_order, id
            """
        ).fetchall()

        block_rows = conn.execute(
            """
            SELECT page_id, title, subtitle, body, content
            FROM page_blocks
            WHERE is_active = TRUE
            ORDER BY sort_order, id
            """
        ).fetchall()

        blocks_by_page: dict[int, list[str]] = {}
        for page_id, title, subtitle, body, content in block_rows:
            chunks = [_plain(title), _plain(subtitle), _plain(body), _plain(content)]
            blocks_by_page.setdefault(int(page_id), []).append(" ".join(chunk for chunk in chunks if chunk))

        for page_id, slug, title, seo_title, seo_description in page_rows:
            slug_text = str(slug or "")
            page_content = "\n".join([
                _plain(seo_title),
                _plain(seo_description),
                *blocks_by_page.get(int(page_id), []),
            ])
            docs.append({
                "section": "Страницы",
                "title": _plain(title),
                "content": page_content,
                "excerpt": _plain(seo_description) or page_content,
                "url": "/" if slug_text == "home" else f"/{slug_text}",
            })

        # Главная: верхние и обычные слайды + карточки верхнего слайда.
        for title, text in conn.execute(
            """
            SELECT title, text
            FROM home_slides
            WHERE is_active = TRUE
            ORDER BY sort_order, id
            """
        ).fetchall():
            docs.append({
                "section": "Главная",
                "title": _plain(title),
                "content": _plain(text),
                "excerpt": _plain(text),
                "url": "/",
            })

        for title, text, eyebrow, slogan in conn.execute(
            """
            SELECT i.title, i.text, i.eyebrow, i.slogan
            FROM home_slide_items i
            JOIN home_slides s ON s.id = i.slide_id
            WHERE i.is_active = TRUE AND s.is_active = TRUE
            ORDER BY i.sort_order, i.id
            """
        ).fetchall():
            docs.append({
                "section": "Главная",
                "title": _plain(title),
                "content": _plain(" ".join(filter(None, [eyebrow or "", slogan or "", text or ""]))),
                "excerpt": _plain(text),
                "url": "/",
            })

        # Меню сайта. Пункты с заглушечным URL («#» / пустой) в выдачу не
        # берём: ссылка никуда не ведёт, такой результат — мусор.
        for title, url in conn.execute(
            """
            SELECT label, url
            FROM site_menu_items
            WHERE is_active = TRUE
            ORDER BY sort_order, id
            """
        ).fetchall():
            clean_url = _plain(url)
            if clean_url in ("", "#"):
                continue
            docs.append({
                "section": "Меню сайта",
                "title": _plain(title),
                "content": _plain(url),
                "excerpt": "",
                "url": clean_url,
            })

    return _format_answer(query, docs, limit=limit)
