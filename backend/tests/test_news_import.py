"""Импорт новостей: удаление встроенных изображений из текста."""

from __future__ import annotations

from backend.importer.news_import import html_to_text
from backend.migrations.migrate_news_clean_img_leftovers import clean_news_text


def test_html_to_text_removes_complete_img_tag():
    fragment = (
        "<p>Текст новости</p>"
        '<img src="https://albion.su/a.jpg" '
        'style="width: 200px; height: 150px;" />'
    )

    result = html_to_text(fragment)

    assert result == "Текст новости"
    assert "style=" not in result
    assert "/>" not in result


def test_clean_news_text_removes_orphan_attribute_lines():
    content = (
        "Первый абзац\n"
        'style="width: 200px; height: 113px;" /> '
        'style="width: 151px; height: 113px;" />\n'
        "Второй абзац\n"
        'style="width: 267px; height: 150px;" />'
    )

    assert clean_news_text(content) == "Первый абзац\nВторой абзац"
    assert clean_news_text(None) is None


def test_clean_news_text_keeps_regular_html():
    content = '<p>Текст</p><img src="/a.jpg" style="width: 200px;" />'

    assert clean_news_text(content) == content
