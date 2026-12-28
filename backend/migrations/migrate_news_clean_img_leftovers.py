"""Чистка хвостов <img> в текстах новостей.

Старый импортёр вырезал у встроенных картинок только часть тега
(до src="...") и оставлял в тексте фрагменты вида
style="width: 200px; height: 150px;" />. Миграция удаляет такие
одиночные строки из news.content и news.excerpt.

Идемпотентно. Запуск:
    .venv/bin/python -m backend.migrations.migrate_news_clean_img_leftovers
"""
from __future__ import annotations

import re

from backend.services.data_service import get_connection


# Строка целиком состоит из одного или нескольких «осиротевших» атрибутов
# HTML-тега (без открывающего <img ...>).
ORPHAN_ATTRS_LINE_RE = re.compile(
    r'^[ \t]*(?:(?:[A-Za-z_:][-A-Za-z0-9_:.]*="[^"]*"[ \t]*)+(?:/?>)[ \t]*)+$'
)


def clean_news_text(value: str | None) -> str | None:
    if value is None:
        return None

    lines = value.splitlines()
    kept = [line for line in lines if not ORPHAN_ATTRS_LINE_RE.match(line)]

    if len(kept) == len(lines):
        return value

    return "\n".join(kept).strip()


def run() -> None:
    updated = 0

    with get_connection() as conn:
        with conn.transaction():
            rows = conn.execute(
                "SELECT id, content, excerpt FROM news ORDER BY id"
            ).fetchall()

            for news_id, content, excerpt in rows:
                new_content = clean_news_text(content)
                new_excerpt = clean_news_text(excerpt)

                if new_content == content and new_excerpt == excerpt:
                    continue

                conn.execute(
                    "UPDATE news SET content = %s, excerpt = %s WHERE id = %s",
                    (new_content, new_excerpt, news_id),
                )
                updated += 1

    print(f"ALBION · Новости: очищено от хвостов <img> — {updated}")


if __name__ == "__main__":
    run()
