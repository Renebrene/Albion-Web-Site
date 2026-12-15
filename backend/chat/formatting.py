from __future__ import annotations

from typing import Any
from urllib.parse import quote, urlencode

# Поля результата чата, которые реально использует интерфейс (карточки,
# месяцы, портфель, просмотр фото). Полные объекты поиска содержат много
# служебных и дублирующихся полей; для чата они не нужны, а payload растёт
# в разы (50 карточек — это сотни килобайт).
CHAT_ITEM_FIELDS = (
    "id",
    "address",
    "city",
    "district",
    "side",
    "type",
    "size",
    "price",
    "load_percent",
    "lat",
    "lng",
    "monthly_prices",
    "monthly_statuses",
    "month_texts",
)

MONTH_NAMES = {
    1: "январь",
    2: "февраль",
    3: "март",
    4: "апрель",
    5: "май",
    6: "июнь",
    7: "июль",
    8: "август",
    9: "сентябрь",
    10: "октябрь",
    11: "ноябрь",
    12: "декабрь",
}

MONTH_NAMES_CAPITALIZED = {
    number: name.capitalize() for number, name in MONTH_NAMES.items()
}


def catalog_url(
    query: Any, *, catalog_year: int | None = None, city: str | None = None, media_type: str | None = None
) -> str:
    """Читаемая ссылка на отфильтрованный каталог по условиям запроса.

    Параметры понимает страница /vozmozhnosti (?city=&type=&months=&address=).
    Месяцы класть только для года каталога: фильтр каталога сравнивает лишь
    название месяца, поэтому «январь 2027» превратился бы в январь каталога.
    ``city``/``media_type`` позволяют подставить каноническое написание из БД
    (фильтр каталога сравнивает значения точно).
    """
    params: list[tuple[str, str]] = []

    city_value = city if city is not None else str(getattr(query, "city", "") or "")
    district = str(getattr(query, "district", "") or "").strip()
    address = str(getattr(query, "address", "") or "").strip()
    media_value = media_type if media_type is not None else str(getattr(query, "media_type", "") or "")
    city_value = city_value.strip()
    media_value = media_value.strip()

    if city_value:
        params.append(("city", city_value))
    elif district:
        # Название района каталог ищет текстовым поиском (city/district/address).
        params.append(("address", district))

    if media_value and "|" not in media_value:
        params.append(("type", media_value))

    months = []
    try:
        months = list(query.get_months() or [])
    except Exception:  # noqa: BLE001
        months = []
    single_month = getattr(query, "month", None)
    if single_month and single_month not in months:
        months = [single_month, *months]

    if months:
        query_year = getattr(query, "year", None)
        if catalog_year is None or not query_year or int(query_year) == int(catalog_year):
            for month in months:
                name = MONTH_NAMES_CAPITALIZED.get(int(month))
                if name:
                    params.append(("months", name))
            if len(months) > 1 and str(getattr(query, "period_mode", "")).upper() == "ALL":
                params.append(("monthLogic", "AND"))

    if address and city_value:
        params.append(("address", address))

    params.append(("mode", "list"))
    return "/vozmozhnosti?" + urlencode(params, quote_via=quote)


def catalog_link_suffix(
    query: Any, *, catalog_year: int | None = None, city: str | None = None, media_type: str | None = None
) -> str:
    """Строка-ссылка для добавления в ответ при пустой выборке."""
    return (
        "\n\nСмотреть по этим условиям в каталоге: "
        + catalog_url(query, catalog_year=catalog_year, city=city, media_type=media_type)
    )


def _period(query: Any) -> str:
    months = query.get_months()
    if not months:
        return str(query.year)
    names = [MONTH_NAMES.get(month, str(month)) for month in months]
    return ", ".join(names) + f" {query.year}"


def format_answer(
    query: Any,
    items: list[dict[str, Any]],
    *,
    total: int | None = None,
    catalog_year: int | None = None,
    catalog_city: str | None = None,
    catalog_media_type: str | None = None,
) -> str:
    count = len(items) if total is None else total
    subject = query.media_type or "рекламных конструкций"
    if query.district:
        d = str(query.district)
        if d.upper().startswith("ТРАССА"):
            subject += f" на трассе {d.replace('ТРАССА', '', 1).strip()}"
        else:
            subject += f" в районе {d}"
    elif query.city:
        c = str(query.city)
        if c.upper().startswith("ТРАССА"):
            subject += f" на трассе {c.replace('ТРАССА', '', 1).strip()}"
        else:
            subject += f" в городе {c}"

    if query.availability == "FREE":
        subject = f"свободных {subject}"

    if query.sort_by == "load_asc":
        return (
            f"Найдено {count} {subject} с наименьшей загрузкой "
            f"за {_period(query)}."
        )

    if query.address and items and query.min_price is None and query.max_price is None:
        prices = [item.get("price") for item in items if item.get("price") is not None]
        if prices:
            if len(set(prices)) == 1:
                return (
                    f"Цена {subject} по адресу {query.address}: "
                    f"{prices[0]:,}".replace(",", " ") + " ₽."
                )
            low, high = min(prices), max(prices)
            return (
                f"Цена {subject} по адресу {query.address}: "
                f"от {low:,}".replace(",", " ")
                + f" до {high:,}".replace(",", " ") + " ₽."
            )
        return f"По адресу {query.address} найдено {count} вариантов {subject}."

    if count == 0:
        if query.address:
            return (
                f"По адресу {query.address} ничего не найдено. "
                "Проверьте написание улицы/номера или попробуйте без номера дома."
                + catalog_link_suffix(query, catalog_year=catalog_year, city=catalog_city, media_type=catalog_media_type)
            )
        return (
            f"По заданным условиям ничего не найдено за {_period(query)}."
            + catalog_link_suffix(query, catalog_year=catalog_year, city=catalog_city, media_type=catalog_media_type)
        )

    return f"Найдено {count} {subject} за {_period(query)}."


def format_area_answer(
    places: list[str],
    items: list[dict[str, Any]],
    *,
    total: int | None = None,
) -> str:
    """Простой ответ для поиска вокруг населённого пункта.

    Только название пункта, количество вариантов и сами варианты —
    без источника координат, радиуса и LLM-фразировки.
    """
    lines: list[str] = []
    if places:
        lines.append(", ".join(dict.fromkeys(places)))

    count = len(items) if total is None else total
    mod10, mod100 = count % 10, count % 100
    if mod10 == 1 and mod100 != 11:
        word = "вариант"
    elif 2 <= mod10 <= 4 and not 12 <= mod100 <= 14:
        word = "варианта"
    else:
        word = "вариантов"
    lines.append(f"Найдено {count} {word}.")

    for index, item in enumerate(items, 1):
        address = (
            item.get("address")
            or item.get("name")
            or item.get("title")
            or "без адреса"
        )
        details: list[str] = []
        if item.get("side"):
            details.append(f"сторона {item['side']}")
        media = item.get("type") or item.get("media_type")
        if media:
            details.append(str(media))
        if item.get("size"):
            details.append(str(item["size"]))

        line = f"{index}. {address}"
        if details:
            line += " — " + ", ".join(details)
        if item.get("price") is not None:
            price = f"{int(item['price']):,}".replace(",", " ")
            line += f" — {price} ₽"
        lines.append(line)

    remaining = count - len(items)
    if remaining > 0:
        lines.append(f"… и ещё {remaining} — откройте на карте или в списке.")

    return "\n".join(lines)


def compact_chat_item(item: dict[str, Any]) -> dict[str, Any]:
    """Оставить только поля, которые рисует чат.

    Полный результат поиска содержит дубли: ``name``/``title``,
    ``lat``/``latitude``, ``photo``/``photo_url``/``photo_large``,
    ``monthly`` и ``monthly_prices``. Для 50 карточек такие дубли дают
    десятки килобайт впустую. Полные объекты по-прежнему используются для
    ``actions`` и LLM-ответа; урезается только то, что уходит в ``items``.
    """
    result: dict[str, Any] = {}

    for field in CHAT_ITEM_FIELDS:
        if field in item and item[field] is not None:
            result[field] = item[field]

    # Координаты: в старых выгрузках встречаются длинные имена.
    if "lat" not in result and item.get("latitude") is not None:
        result["lat"] = item["latitude"]
    if "lng" not in result and item.get("longitude") is not None:
        result["lng"] = item["longitude"]

    # Адрес — основная подпись; имя нужно только как запасной вариант.
    if not result.get("address"):
        fallback_name = item.get("name") or item.get("title")
        if fallback_name:
            result["name"] = fallback_name

    # Тип — основное поле; media_type оставляем только при его отсутствии.
    if not result.get("type") and item.get("media_type"):
        result["type"] = item["media_type"]

    # Медиа: миниатюра и крупный вариант нужны всегда, card/url — только
    # если крупного нет (иначе это тот же файл под другим именем).
    for field in ("photo_thumb", "photo_large", "map_thumb", "map_large"):
        if item.get(field):
            result[field] = item[field]

    if item.get("photo") and not result.get("photo_large"):
        result["photo"] = item["photo"]
    if item.get("photo_url") and not (
        result.get("photo_large") or result.get("photo")
    ):
        result["photo_url"] = item["photo_url"]
    if item.get("map_card") and not result.get("map_large"):
        result["map_card"] = item["map_card"]

    # Старый/внешний формат без monthly_prices: фронтенд умеет читать
    # `monthly` как запасной вариант, поэтому не выбрасываем его.
    if "monthly_prices" not in result and item.get("monthly"):
        result["monthly"] = item["monthly"]

    # ``map`` — исходная ссылка на Яндекс.Диск. Если она совпадает с
    # локальной картой, это просто дубль.
    map_value = item.get("map")
    if map_value and map_value not in {
        item.get("map_card"),
        item.get("map_large"),
        item.get("map_thumb"),
    }:
        result["map"] = map_value

    return result


def actions_for(items: list[dict[str, Any]]) -> dict[str, Any]:
    ids = [int(item["id"]) for item in items if item.get("id") is not None]
    has_coordinates = any(
        item.get("lat") is not None and item.get("lng") is not None
        for item in items
    )
    has_media = any(
        item.get("photo")
        or item.get("photo_large")
        or item.get("map_large")
        for item in items
    )
    return {
        "map": {
            "available": has_coordinates,
            "item_ids": ids,
            "reason": None if has_coordinates else "У результатов нет координат",
        },
        "list": {"available": bool(items)},
        "media": {"available": has_media, "item_ids": ids},
        "portfolio": {"available": bool(items), "item_ids": ids},
        "export": {
            "available": bool(items),
            "formats": ["xlsx", "docx", "pdf"],
        },
    }
