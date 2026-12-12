"""PUT /api/admin/site/menu: отсутствующая секция не должна очищаться."""

from __future__ import annotations

import pytest

from backend.api.admin_site_menu import (
    MenuItem,
    MenuUpdatePayload,
    admin_update_menu,
)


@pytest.fixture
def captured(monkeypatch):
    seen = {}

    def fake_update_menu_items(main=None, footer=None):
        seen["main"] = main
        seen["footer"] = footer
        return {}

    monkeypatch.setattr(
        "backend.api.admin_site_menu.svc.update_menu_items",
        fake_update_menu_items,
    )
    return seen


def test_only_footer_leaves_main_untouched(captured):
    item = MenuItem(label="Подвал", url="/x")
    admin_update_menu(MenuUpdatePayload(footer=[item]), auth={"id": 1})

    assert captured["main"] is None
    assert captured["footer"] == [item.model_dump()]


def test_only_main_leaves_footer_untouched(captured):
    item = MenuItem(label="Главное", url="/y")
    admin_update_menu(MenuUpdatePayload(main=[item]), auth={"id": 1})

    assert captured["footer"] is None
    assert captured["main"] == [item.model_dump()]


def test_explicit_empty_list_still_clears_section(captured):
    admin_update_menu(MenuUpdatePayload(footer=[]), auth={"id": 1})

    assert captured["footer"] == []
    assert captured["main"] is None
