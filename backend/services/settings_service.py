"""Сервис настроек внешнего вида.

Схема SETTINGS_SCHEMA описывает редактируемые параметры; список легко
расширять по мере определения элементов, которые нужно настраивать.
Текущие значения хранятся в site_settings (ключ 'appearance', JSON),
наборы — в settings_presets (JSONB).
"""
from __future__ import annotations

import json
import re
from typing import Any

from backend.services.data_service import get_connection


SETTINGS_KEY = "appearance"

FONT_OPTIONS = [
    {"label": "Inter", "value": "Inter"},
    {"label": "Roboto", "value": "Roboto"},
    {"label": "PT Sans", "value": "PT Sans"},
    {"label": "Montserrat", "value": "Montserrat"},
    {"label": "Manrope", "value": "Manrope"},
    {"label": "Системный", "value": "system"},
]

WEIGHT_OPTIONS = [
    {"label": "Обычный (400)", "value": "400"},
    {"label": "Средний (500)", "value": "500"},
    {"label": "Полужирный (600)", "value": "600"},
    {"label": "Жирный (700)", "value": "700"},
    {"label": "Очень жирный (800)", "value": "800"},
]

# Праздничные слои поверх логотипа. Пресеты задают рисовку и даты по
# умолчанию; в настройках хранится список слоёв (JSON-строка), порядок —
# приоритет: побеждает последний активный слой.
HOLIDAY_PRESETS: dict[str, dict[str, str]] = {
    "new_year": {
        "title": "Новый год",
        "start": "12-01",
        "end": "01-31",
    },
    "feb23": {
        "title": "23 февраля",
        "start": "02-20",
        "end": "02-24",
    },
    "mar8": {
        "title": "8 Марта",
        "start": "03-05",
        "end": "03-09",
    },
    "may9": {
        "title": "9 Мая",
        "start": "05-07",
        "end": "05-10",
    },
}

DEFAULT_HOLIDAY_LAYERS: list[dict[str, Any]] = [
    {
        "id": "new-year",
        "preset": "new_year",
        "title": "Новый год",
        "enabled": True,
        "auto": True,
        "start": "12-01",
        "end": "01-31",
    },
    {
        "id": "defenders-day",
        "preset": "feb23",
        "title": "23 февраля",
        "enabled": True,
        "auto": True,
        "start": "02-20",
        "end": "02-24",
    },
    {
        "id": "womens-day",
        "preset": "mar8",
        "title": "8 Марта",
        "enabled": True,
        "auto": True,
        "start": "03-05",
        "end": "03-09",
    },
    {
        "id": "victory-day",
        "preset": "may9",
        "title": "9 Мая",
        "enabled": True,
        "auto": True,
        "start": "05-07",
        "end": "05-10",
    },
]

_HOLIDAY_DATE_RE = re.compile(
    r"^(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])$"
)
_HOLIDAY_MAX_LAYERS = 50

# Описание редактируемых параметров.
# type: text | number | color | select | toggle
# Для select обязательно options: [{label, value}]
# group: блок формы в админке ('appearance' по умолчанию, 'map' — карта)
SETTINGS_SCHEMA: list[dict[str, Any]] = [
    {
        "key": "font_family",
        "label": "Основной шрифт сайта",
        "type": "select",
        "options": FONT_OPTIONS,
        # Локальный самохостинг: шрифт лежит в frontend/src/assets/fonts
        # и подключается @font-face, не зависит от браузера и ОС.
        "default": "Inter",
    },
    {
        "key": "font_heading",
        "label": "Шрифт заголовков",
        "type": "select",
        "options": FONT_OPTIONS,
        "default": "Inter",
    },
    {
        "key": "font_size_base",
        "label": "Базовый размер шрифта, px",
        "type": "number",
        "default": "16",
    },
    {
        "key": "heading_weight",
        "label": "Насыщенность заголовков",
        "type": "select",
        "options": WEIGHT_OPTIONS,
        "default": "800",
    },
    {
        "key": "color_accent",
        "label": "Акцентный цвет",
        "type": "color",
        "default": "#e12a1f",
    },
    {
        "key": "color_background",
        "label": "Цвет фона страниц",
        "type": "color",
        "default": "#f3f5f6",
    },
    {
        "key": "color_text",
        "label": "Цвет основного текста",
        "type": "color",
        "default": "#17212b",
    },
    {
        "key": "radius_cards",
        "label": "Скругление карточек, px",
        "type": "number",
        "default": "18",
    },
    {
        "key": "radius_buttons",
        "label": "Скругление кнопок, px",
        "type": "number",
        "default": "10",
    },
    {
        "key": "map_engine",
        "label": "Оператор карты",
        "type": "select",
        "group": "map",
        "options": [
            {"label": "OpenStreetMap (Leaflet)", "value": "osm"},
            {
                "label": "PMTiles — оффлайн-карта Ростовской области",
                "value": "pmtiles",
            },
            {"label": "Яндекс.Карты", "value": "yandex"},
        ],
        "default": "osm",
    },
    {
        "key": "map_pmtiles_url",
        "label": "URL PMTiles-файла (оффлайн-карта)",
        "type": "text",
        "group": "map",
        "default": "/storage/map/rostov.pmtiles",
    },
    {
        "key": "catalog_layout",
        "label": "Вариант отображения карты/списка/поиска по точке",
        "type": "select",
        "group": "map",
        "options": [
            {"label": "Старый", "value": "old"},
            {"label": "Новый", "value": "new"},
        ],
        "default": "old",
    },
    {
        "key": "filter_availability",
        "label": "Экспериментальная логика фильтров: форматы и месяцы по выбранным городам",
        "type": "toggle",
        "group": "map",
        "default": "false",
    },
    # Логика цвета точек на карте:
    #   three — три цвета (свободно / частично занято / занято);
    #   two   — два цвета (зелёный, если есть хоть одна свободная
    #           поверхность; иначе красный — всё занято/резерв/утверждение).
    {
        "key": "map_color_mode",
        "label": "Цвета точек на карте",
        "type": "select",
        "group": "map",
        "options": [
            {
                "label": "Три цвета: свободно / частично / занято",
                "value": "three",
            },
            {
                "label": "Два цвета: есть свободная / всё занято",
                "value": "two",
            },
        ],
        "default": "three",
    },
    # Цвета точек на карте: состояние конструкции по выбранным месяцам.
    # Используются и в маркерах (Leaflet/Яндекс), и в подписях статусов.
    {
        "key": "map_color_free",
        "label": "Цвет точки: свободно",
        "type": "color",
        "group": "map",
        "default": "#2ea66d",
    },
    {
        "key": "map_color_busy",
        "label": "Цвет точки: занято",
        "type": "color",
        "group": "map",
        "default": "#e24b42",
    },
    {
        "key": "map_lazy_popups",
        "label": "Ленивые попапы (только движок OSM)",
        "type": "toggle",
        "group": "map",
        "default": "false",
    },
    {
        "key": "map_construction_icons",
        "label": "Значки конструкций (последние 3 уровня увеличения)",
        "type": "toggle",
        "group": "map",
        "default": "true",
    },
    {
        "key": "map_color_mixed",
        "label": "Цвет точки: частично занято",
        "type": "color",
        "group": "map",
        "default": "#e6a51c",
    },
    # ----------------------------------------------------------------
    # Отображение сторон — отдельный блок настроек.
    #   available_mode  — по поверхностям (A(1), A(2)…) или «общее» (свернуть
    #                     поверхности в одну сторону);
    #   show_dyn_count  — показывать ли количество поверхностей у динамики
    #                     («динамика (5)»).
    # Действует в списке «Возможности», попапах карты и умном чате.
    # ----------------------------------------------------------------
    {
        "key": "available_mode",
        "label": "Отображение сторон",
        "type": "select",
        "group": "sides",
        "options": [
            {"label": "По поверхностям", "value": "surfaces"},
            {"label": "Общее", "value": "sides"},
        ],
        "default": "surfaces",
    },
    {
        "key": "show_dyn_count",
        "label": "Показывать количество динамических сторон",
        "type": "toggle",
        "group": "sides",
        "default": "true",
    },
    # ----------------------------------------------------------------
    # Ссылки на каталог. Режим влияет только на генерацию: разбор всегда
    # понимает и читаемую схему, и компактный токен.
    # ----------------------------------------------------------------
    {
        "key": "url_state_mode",
        "label": "Формат ссылки на каталог",
        "type": "select",
        "group": "links",
        "options": [
            {"label": "Читаемая (?city=…&type=…)", "value": "readable"},
            {"label": "Компактная (?s=v1-…)", "value": "compact"},
        ],
        "default": "readable",
    },
    {
        "key": "url_state_token_format",
        "label": "Алфавит компактной ссылки",
        "type": "select",
        "group": "links",
        "options": [
            {"label": "Base64Url — короче", "value": "base64url"},
            {"label": "Base32 — удобно диктовать", "value": "base32"},
        ],
        "default": "base64url",
    },
    # ----------------------------------------------------------------
    # Праздничные слои поверх логотипа. UI рисует отдельный редактор
    # (тип layers), а значение хранится JSON-строкой, чтобы уложиться
    # в текущую схему строковых настроек.
    # ----------------------------------------------------------------
    {
        "key": "holiday_layers",
        "label": "Праздничные слои",
        "type": "layers",
        "group": "holidays",
        "default": json.dumps(DEFAULT_HOLIDAY_LAYERS, ensure_ascii=False),
    },
]

# Список ключей в порядке формы (для фронта)
SCHEMA_KEYS = [item["key"] for item in SETTINGS_SCHEMA]

# Ключи-цвета: значение должно быть hex (#RGB/#RRGGBB/#RRGGBBAA). Иначе цвет
# попадает в SVG (fill) и CSS-переменные, где произвольная строка недопустима.
_HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
_COLOR_KEYS = {item["key"] for item in SETTINGS_SCHEMA if item.get("type") == "color"}


def _default_appearance() -> dict[str, str]:
    return {item["key"]: str(item["default"]) for item in SETTINGS_SCHEMA}


def _read_current(conn) -> dict[str, str]:
    row = conn.execute(
        "SELECT value FROM site_settings WHERE key = %s",
        (SETTINGS_KEY,),
    ).fetchone()

    stored: dict = {}

    if row and row[0]:
        try:
            parsed = json.loads(row[0])
            if isinstance(parsed, dict):
                stored = parsed
        except (json.JSONDecodeError, TypeError):
            stored = {}

    defaults = _default_appearance()
    defaults.update(stored)

    return defaults


def _write_current(conn, values: dict[str, str]) -> None:
    conn.execute(
        """
        INSERT INTO site_settings (key, value, value_type, description)
        VALUES (%s, %s, 'json', 'Текущие настройки внешнего вида (JSON)')
        ON CONFLICT (key) DO UPDATE
        SET value = EXCLUDED.value, updated_at = NOW()
        """,
        (SETTINGS_KEY, json.dumps(values, ensure_ascii=False)),
    )


def _schema_payload(include_defaults: bool = True) -> dict:
    return {
        "schema": SETTINGS_SCHEMA,
        "defaults": _default_appearance() if include_defaults else {},
    }


def get_settings() -> dict:
    """Текущие настройки + схема + наборы (для админки и публично)."""
    with get_connection() as conn:
        current = _read_current(conn)

        presets = conn.execute(
            """
            SELECT id, name, created_at
            FROM settings_presets
            ORDER BY created_at DESC, id DESC
            """
        ).fetchall()

    return {
        "current": current,
        "presets": [
            {
                "id": row[0],
                "name": row[1],
                "created_at": (
                    row[2].isoformat(timespec="seconds") if row[2] else None
                ),
            }
            for row in presets
        ],
        **_schema_payload(),
    }


def get_public_settings() -> dict:
    """Публичные настройки для применения к элементам сайта.

    Возвращает только текущие значения по ключам схемы — фронт может
    мапить их на CSS-переменные. Пустой объект, если схема не определена.
    """
    with get_connection() as conn:
        current = _read_current(conn)

    if not SETTINGS_SCHEMA:
        return {}

    return {key: current.get(key, "") for key in SCHEMA_KEYS}


def normalize_holiday_layers(raw: Any) -> str:
    """Проверяет и нормализует JSON праздничных слоёв.

    Возвращает компактную JSON-строку со стабильным порядком полей.
    Пустой список допустим — он отключает все праздничные слои.
    """
    if isinstance(raw, str):
        text = raw.strip()

        if not text:
            source: Any = []
        else:
            try:
                source = json.loads(text)
            except (json.JSONDecodeError, TypeError) as exc:
                raise ValueError(
                    "Праздничные слои: ожидается корректный JSON-список"
                ) from exc
    else:
        source = raw

    if not isinstance(source, list):
        raise ValueError("Праздничные слои должны быть списком")

    if len(source) > _HOLIDAY_MAX_LAYERS:
        raise ValueError(
            f"Праздничных слоёв слишком много (максимум {_HOLIDAY_MAX_LAYERS})"
        )

    result: list[dict[str, Any]] = []

    for index, item in enumerate(source):
        if not isinstance(item, dict):
            raise ValueError("Каждый праздничный слой должен быть объектом")

        preset_id = str(item.get("preset") or "").strip()
        preset = HOLIDAY_PRESETS.get(preset_id)

        if preset is None:
            raise ValueError(
                f"Неизвестный праздничный пресет: {preset_id or '—'}"
            )

        def _date(field: str) -> str:
            value = str(item.get(field) or "").strip()

            if not _HOLIDAY_DATE_RE.match(value):
                raise ValueError(
                    "Праздничный слой: дата "
                    f"«{field}» должна быть в формате ММ-ДД"
                )

            return value

        start = _date("start") if item.get("start") else preset["start"]
        end = _date("end") if item.get("end") else preset["end"]

        layer_id = re.sub(
            r"[^\w-]+", "-", str(item.get("id") or "").strip()
        ).strip("-")

        if not layer_id:
            layer_id = f"{preset_id}-{index + 1}"

        title = str(item.get("title") or "").strip() or preset["title"]

        result.append(
            {
                "id": layer_id,
                "preset": preset_id,
                "title": title[:120],
                "enabled": bool(item.get("enabled", True)),
                "auto": bool(item.get("auto", True)),
                "start": start,
                "end": end,
            }
        )

    return json.dumps(result, ensure_ascii=False)


def save_settings(settings: dict) -> dict:
    """Сохраняет текущие настройки (принимает любые ключи схемы)."""
    with get_connection() as conn:
        with conn.transaction():
            current = _read_current(conn)

            if not isinstance(settings, dict):
                raise ValueError("Настройки должны быть объектом")

            for key, value in settings.items():
                if key in SCHEMA_KEYS:
                    if key in _COLOR_KEYS and not _HEX_COLOR_RE.match(
                        str(value).strip()
                    ):
                        raise ValueError(
                            f"Некорректный цвет для настройки «{key}»: ожидается #RRGGBB"
                        )

                    if key == "holiday_layers":
                        current[key] = normalize_holiday_layers(value)
                        continue

                    current[key] = str(value)

            _write_current(conn, current)

    return get_settings()


def create_preset(name: str) -> dict:
    name = (name or "").strip()

    if not name:
        raise ValueError("Укажите название набора")

    with get_connection() as conn:
        with conn.transaction():
            exists = conn.execute(
                "SELECT 1 FROM settings_presets WHERE name = %s",
                (name,),
            ).fetchone()

            if exists:
                raise ValueError("Набор с таким названием уже существует")

            current = _read_current(conn)

            conn.execute(
                """
                INSERT INTO settings_presets (name, payload)
                VALUES (%s, %s)
                """,
                (
                    name,
                    json.dumps(current, ensure_ascii=False),
                ),
            )

    return get_settings()


def delete_preset(preset_id: int) -> dict:
    with get_connection() as conn:
        with conn.transaction():
            conn.execute(
                "DELETE FROM settings_presets WHERE id = %s",
                (preset_id,),
            )

    return get_settings()


def apply_preset(preset_id: int) -> dict:
    with get_connection() as conn:
        with conn.transaction():
            row = conn.execute(
                "SELECT payload FROM settings_presets WHERE id = %s",
                (preset_id,),
            ).fetchone()

            if row is None:
                raise ValueError("Набор не найден")

            payload = row[0] if isinstance(row[0], dict) else json.loads(
                row[0] if row[0] else "{}"
            )

            current = _read_current(conn)

            for key in SCHEMA_KEYS:
                if key in payload:
                    current[key] = str(payload[key])

            _write_current(conn, current)

    return get_settings()


def reset_to_defaults() -> dict:
    with get_connection() as conn:
        with conn.transaction():
            _write_current(conn, _default_appearance())

    return get_settings()