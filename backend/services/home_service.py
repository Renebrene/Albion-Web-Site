"""Главная страница: вертикальные слайды и горизонтальные карточки.

Слайд = фото + заголовок + текст + (необязательная) кнопка.
У верхнего слайда (is_hero) дополнительно есть горизонтальные карточки
(home_slide_items), которые листаются каруселью.
"""
from __future__ import annotations

from typing import Any, Optional

from pathlib import Path

from backend.services.data_service import PROJECT_DIR, get_connection
from backend.services.cms_url import clean_cms_url
from backend.services.media_paths import (
    fetch_active_import_key,
    resolve_import_url,
)


_SLIDE_FIELDS = (
    "title",
    "text",
    "button_label",
    "button_url",
    "image_path",
    "code",
)

# Код баннера — самостоятельный HTML-документ, который открывается в
# sandbox-iframe на слайде главной. Ограничение защищает БД и ответы API.
MAX_CODE_BYTES = 512 * 1024

# Стартовый/эталонный код баннера: из него заполняется новый слайд и
# кнопка «Сбросить к стандартному» в админке.
DEFAULT_BANNER_PATH = (
    PROJECT_DIR / "backend" / "templates" / "road_banner.html"
)

# CSP для документа баннера. Он живёт в sandbox-iframe без allow-same-origin,
# поэтому inline-скрипты и three.js с CDN здесь разрешены, а всё остальное —
# нет. Должна совпадать с location в deploy/nginx.conf.example.
BANNER_CODE_CSP = (
    "sandbox allow-scripts; "
    "default-src 'none'; "
    "script-src 'unsafe-inline' https://cdn.jsdelivr.net; "
    "style-src 'unsafe-inline'; "
    "img-src data: blob:; "
    "font-src data:; "
    "connect-src 'self' https://cdn.jsdelivr.net https://api.open-meteo.com http://127.0.0.1:* http://localhost:*; "
    "worker-src blob:; "
    "base-uri 'none'; "
    "form-action 'none'; "
    "frame-ancestors 'self'"
)


def get_default_banner_code() -> str:
    """Эталонный HTML-код баннера (файл в репозитории)."""
    try:
        return DEFAULT_BANNER_PATH.read_text(encoding="utf-8")
    except OSError:
        return ""

_ITEM_FIELDS = (
    "title",
    "text",
    "eyebrow",
    "slogan",
    "button_label",
    "button_url",
    "button2_label",
    "button2_url",
    "image_path",
    "extra",
)

# Поля кнопки (home_slide_buttons): подпись, ссылка, вид ('primary'|'ghost').
_BUTTON_FIELDS = ("label", "url", "variant")

BUTTON_VARIANTS = ("primary", "ghost")


def _button_dict(row) -> dict:
    (
        button_id,
        slide_id,
        item_id,
        sort_order,
        label,
        url,
        variant,
        is_active,
    ) = row

    return {
        "id": button_id,
        "slide_id": slide_id,
        "item_id": item_id,
        "sort_order": sort_order,
        "label": label or "",
        "url": url or "",
        "variant": variant or "primary",
        "is_active": is_active,
    }


def _webp_exists(url: str) -> bool:
    if not url.endswith(".webp"):
        return False

    return (Path(PROJECT_DIR) / url.lstrip("/")).is_file()


def _slide_image(
    image_path: str | None,
    kind: str,
    active_key: str | None,
) -> str:
    """Слайд/hero получает WebP: hero — large 1600, обычный слайд — card 640."""
    raw = str(image_path or "").strip()

    if raw.startswith(("http://", "https://")):
        return raw

    url = resolve_import_url(raw, active_key)

    if not url or not url.lower().endswith((".jpg", ".jpeg")):
        return url

    if kind == "hero" and "/photo/card/" in url:
        large = f"{url.replace('/photo/card/', '/photo/large/')[:-4]}.webp"

        if _webp_exists(large):
            return large

    candidate = f"{url[:-4]}.webp"

    if _webp_exists(candidate):
        return candidate

    return url


def _clean_code(value: Any) -> str:
    """Проверяет размер кода баннера в байтах (не символах)."""
    code = str(value or "")

    if len(code.encode("utf-8")) > MAX_CODE_BYTES:
        raise ValueError(
            f"Код баннера больше {MAX_CODE_BYTES // 1024} КБ"
        )

    return code


def _slide_dict(
    row,
    active_key: str | None = None,
    include_code: bool = False,
) -> dict:
    (
        slide_id,
        sort_order,
        is_hero,
        kind,
        title,
        text,
        button_label,
        button_url,
        image_path,
        code,
        is_active,
        updated_at,
    ) = row

    slide_kind = kind or ("hero" if is_hero else "text")

    slide = {
        "id": slide_id,
        "sort_order": sort_order,
        "is_hero": is_hero,
        "kind": slide_kind,
        "title": title or "",
        "text": text or "",
        "button_label": button_label or "",
        "button_url": button_url or "",
        "image": _slide_image(image_path, slide_kind, active_key),
        "is_active": is_active,
        "has_code": bool(code),
        "updated_at": updated_at.isoformat() if updated_at else None,
        "buttons": [],
        "items": [],
    }

    # Публичный список не тащит сотни килобайт кода: фронтенд получает его
    # отдельным запросом только для активного слайда.
    if include_code:
        slide["code"] = code or ""

    return slide


def _item_dict(row, active_key: str | None = None) -> dict:
    (
        item_id,
        slide_id,
        sort_order,
        title,
        text,
        eyebrow,
        slogan,
        button_label,
        button_url,
        button2_label,
        button2_url,
        image_path,
        extra,
        is_active,
    ) = row

    return {
        "id": item_id,
        "slide_id": slide_id,
        "sort_order": sort_order,
        "title": title or "",
        "text": text or "",
        "eyebrow": eyebrow or "",
        "slogan": slogan or "",
        "button_label": button_label or "",
        "button_url": button_url or "",
        "button2_label": button2_label or "",
        "button2_url": button2_url or "",
        "image": _slide_image(image_path, "item", active_key),
        "extra": extra or "",
        "is_active": is_active,
        "buttons": [],
    }


def _fetch_slides(
    conn,
    *,
    only_active: bool,
    include_code: bool = False,
) -> list[dict]:
    where = "WHERE is_active = TRUE" if only_active else ""

    # Ключ активного импорта — чтобы переписать устаревшие пути к фото
    # (после импорта папка меняется, сохранённый путь отдаёт 404).
    active_key = fetch_active_import_key(conn)

    rows = conn.execute(
        f"""
        SELECT id, sort_order, is_hero, kind, title, text,
               button_label, button_url, image_path, code,
               is_active, updated_at
        FROM home_slides
        {where}
        ORDER BY sort_order, id
        """
    ).fetchall()

    slides = [
        _slide_dict(row, active_key, include_code=include_code)
        for row in rows
    ]
    by_id = {slide["id"]: slide for slide in slides}

    if not by_id:
        return slides

    item_where = "AND is_active = TRUE" if only_active else ""

    items = conn.execute(
        f"""
        SELECT id, slide_id, sort_order, title, text,
               eyebrow, slogan, button_label, button_url,
               button2_label, button2_url, image_path, extra, is_active
        FROM home_slide_items
        WHERE slide_id = ANY(%s) {item_where}
        ORDER BY sort_order, id
        """,
        (list(by_id.keys()),),
    ).fetchall()

    for row in items:
        item = _item_dict(row, active_key)
        slide = by_id.get(item["slide_id"])

        if slide is not None:
            slide["items"].append(item)

    # Кнопки: item_id IS NULL → кнопка слайда, иначе — карточки hero.
    button_where = "AND is_active = TRUE" if only_active else ""

    button_rows = conn.execute(
        f"""
        SELECT id, slide_id, item_id, sort_order, label, url, variant, is_active
        FROM home_slide_buttons
        WHERE slide_id = ANY(%s) {button_where}
        ORDER BY sort_order, id
        """,
        (list(by_id.keys()),),
    ).fetchall()

    items_by_id = {
        item["id"]: item
        for slide in slides
        for item in slide["items"]
    }

    for row in button_rows:
        button = _button_dict(row)
        slide = by_id.get(button["slide_id"])

        if slide is None:
            continue

        if button["item_id"] is None:
            slide["buttons"].append(button)
        else:
            item = items_by_id.get(button["item_id"])

            if item is not None:
                item["buttons"].append(button)

    return slides


def _resolve_storage_url(path: str | None) -> str:
    sp = str(path or "").strip()
    if not sp:
        return ""
    if sp.startswith(("http://", "https://", "/")):
        return sp
    return f"/storage/{sp.lstrip('/')}"


def _promo_dict(row, active_key: str | None = None) -> dict:
    (
        promo_id,
        sort_order,
        title,
        text,
        image_path,
        url,
        is_active,
        updated_at,
        video_path,
        poster_path,
        media_id,
        media_storage_path,
        media_external_url,
        media_preview_path,
        font_size,
    ) = row
    video_url = _resolve_storage_url(video_path)
    if not video_url and media_storage_path:
        video_url = _resolve_storage_url(media_storage_path)
    if not video_url and media_external_url:
        video_url = _resolve_storage_url(media_external_url)
    poster_url = _resolve_storage_url(poster_path)
    if not poster_url and media_preview_path:
        poster_url = _resolve_storage_url(media_preview_path)
    return {
        "id": promo_id,
        "sort_order": sort_order,
        "title": title or "",
        "text": text or "",
        "image": _slide_image(image_path, "promo", active_key),
        "url": url or "",
        "video": video_url,
        "poster": poster_url or _slide_image(image_path, "promo", active_key),
        "media_id": media_id,
        "font_size": (font_size or "14"),
        "is_active": is_active,
        "updated_at": updated_at.isoformat() if updated_at else None,
    }


_PROMO_SELECT = """
    SELECT
        p.id, p.sort_order, p.title, p.text, p.image_path, p.url,
        p.is_active, p.updated_at,
        p.video_path, p.poster_path, p.media_id,
        m.storage_path, m.external_url, m.preview_path,
        p.font_size
    FROM home_promos p
    LEFT JOIN media m ON m.id = p.media_id
"""


def _fetch_promos(conn, *, only_active: bool) -> list[dict]:
    active_key = fetch_active_import_key(conn)
    where = "WHERE p.is_active = TRUE" if only_active else ""
    rows = conn.execute(
        f"""
        {_PROMO_SELECT}
        {where}
        ORDER BY p.sort_order, p.id
        """
    ).fetchall()
    return [_promo_dict(row, active_key) for row in rows]


def list_promos() -> list[dict]:
    with get_connection() as conn:
        return _fetch_promos(conn, only_active=False)


def get_public_promos() -> list[dict]:
    with get_connection() as conn:
        return _fetch_promos(conn, only_active=True)


def create_promo(data: dict) -> dict:
    title = str(data.get("title") or "")
    text = str(data.get("text") or "")
    image_path = str(data.get("image_path") or data.get("image") or "")
    url = clean_cms_url(str(data.get("url") or ""))
    video_path = str(data.get("video_path") or data.get("video") or "")
    poster_path = str(data.get("poster_path") or data.get("poster") or "")
    media_id = data.get("media_id")
    media_id = int(media_id) if media_id else None
    font_size = str(data.get("font_size") or "14").strip().lower().replace("pt", "").replace("px", "")
    try:
        fs = int(float(font_size))
    except Exception:
        fs = 14
    fs = max(6, fs)
    font_size = str(fs)
    is_active = bool(data.get("is_active", True))
    with get_connection() as conn:
        with conn.transaction():
            row = conn.execute(
                "SELECT COALESCE(MAX(sort_order), -1) + 1 FROM home_promos"
            ).fetchone()
            order = int(row[0]) if row else 0
            new = conn.execute(
                """
                INSERT INTO home_promos
                    (sort_order, title, text, image_path, url, is_active, video_path, poster_path, media_id, font_size)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (order, title, text, image_path, url, is_active, video_path, poster_path, media_id, font_size),
            ).fetchone()
    return get_promo(int(new[0]))


def get_promo(promo_id: int) -> Optional[dict]:
    with get_connection() as conn:
        active_key = fetch_active_import_key(conn)
        row = conn.execute(
            f"""
            {_PROMO_SELECT}
            WHERE p.id = %s
            """,
            (int(promo_id),),
        ).fetchone()
    return _promo_dict(row, active_key) if row else None


def update_promo(promo_id: int, data: dict) -> Optional[dict]:
    sets = []
    params: list = []
    mapping = {
        "title": "title",
        "text": "text",
        "image_path": "image_path",
        "image": "image_path",
        "url": "url",
        "video_path": "video_path",
        "video": "video_path",
        "poster_path": "poster_path",
        "poster": "poster_path",
        "font_size": "font_size",
    }
    for src, col in mapping.items():
        if src in data:
            value = str(data.get(src) or "")
            if col == "url":
                value = clean_cms_url(value)
            if col == "font_size":
                raw = value.strip().lower().replace("pt", "").replace("px", "") or "14"
                try:
                    fs = int(float(raw))
                except Exception:
                    fs = 14
                fs = max(6, fs)
                value = str(fs)
            sets.append(f"{col} = %s")
            params.append(value)
    if "media_id" in data:
        mid = data.get("media_id")
        sets.append("media_id = %s")
        params.append(int(mid) if mid else None)
    if "is_active" in data:
        sets.append("is_active = %s")
        params.append(bool(data.get("is_active")))
    if not sets:
        return get_promo(promo_id)
    sets.append("updated_at = NOW()")
    params.append(int(promo_id))
    with get_connection() as conn:
        with conn.transaction():
            conn.execute(
                f"UPDATE home_promos SET {', '.join(sets)} WHERE id = %s",
                tuple(params),
            )
    return get_promo(promo_id)


def delete_promo(promo_id: int) -> bool:
    with get_connection() as conn:
        with conn.transaction():
            cur = conn.execute(
                "DELETE FROM home_promos WHERE id = %s", (int(promo_id),)
            )
    return cur.rowcount > 0


def reorder_promos(ids: list[int]) -> list[dict]:
    clean = [int(value) for value in (ids or [])]
    with get_connection() as conn:
        with conn.transaction():
            for order, promo_id in enumerate(clean):
                conn.execute(
                    "UPDATE home_promos SET sort_order = %s, updated_at = NOW() WHERE id = %s",
                    (order, promo_id),
                )
    return list_promos()


def _video_dict(row) -> dict:
    (
        video_id,
        sort_order,
        title,
        media_id,
        video_path,
        poster_path,
        is_active,
        updated_at,
        media_storage_path,
        media_external_url,
        media_preview_path,
        media_mime,
    ) = row
    url = (video_path or "").strip()
    poster = (poster_path or "").strip()
    if not url and media_storage_path:
        sp = str(media_storage_path)
        if sp.startswith(("http://", "https://", "/")):
            url = sp
        else:
            url = f"/storage/{sp.lstrip('/')}"
    if not url and media_external_url:
        url = str(media_external_url)
    if not poster and media_preview_path:
        sp = str(media_preview_path)
        if sp.startswith(("http://", "https://", "/")):
            poster = sp
        else:
            poster = f"/storage/{sp.lstrip('/')}"
    return {
        "id": video_id,
        "sort_order": sort_order,
        "title": title or "",
        "media_id": media_id,
        "video": url,
        "poster": poster,
        "is_active": is_active,
        "updated_at": updated_at.isoformat() if updated_at else None,
    }


def _fetch_videos(conn, *, only_active: bool) -> list[dict]:
    where = "WHERE v.is_active = TRUE" if only_active else ""
    rows = conn.execute(
        f"""
        SELECT
            v.id, v.sort_order, v.title, v.media_id,
            v.video_path, v.poster_path, v.is_active, v.updated_at,
            m.storage_path, m.external_url, m.preview_path, m.mime_type
        FROM home_videos v
        LEFT JOIN media m ON m.id = v.media_id
        {where}
        ORDER BY v.sort_order, v.id
        """
    ).fetchall()
    return [_video_dict(row) for row in rows]


def list_videos() -> list[dict]:
    with get_connection() as conn:
        return _fetch_videos(conn, only_active=False)


def get_public_videos() -> list[dict]:
    with get_connection() as conn:
        return _fetch_videos(conn, only_active=True)


def create_video(data: dict) -> dict:
    title = str(data.get("title") or "")
    media_id = data.get("media_id")
    video_path = str(data.get("video_path") or data.get("video") or "")
    poster_path = str(data.get("poster_path") or data.get("poster") or "")
    is_active = bool(data.get("is_active", True))
    media_id = int(media_id) if media_id else None
    with get_connection() as conn:
        with conn.transaction():
            row = conn.execute(
                "SELECT COALESCE(MIN(sort_order), 0) - 1 FROM home_videos"
            ).fetchone()
            order = int(row[0]) if row else 0
            new = conn.execute(
                """
                INSERT INTO home_videos (sort_order, title, media_id, video_path, poster_path, is_active)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (order, title, media_id, video_path, poster_path, is_active),
            ).fetchone()
    return get_video(int(new[0]))


def get_video(video_id: int) -> Optional[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT
                v.id, v.sort_order, v.title, v.media_id,
                v.video_path, v.poster_path, v.is_active, v.updated_at,
                m.storage_path, m.external_url, m.preview_path, m.mime_type
            FROM home_videos v
            LEFT JOIN media m ON m.id = v.media_id
            WHERE v.id = %s
            """,
            (int(video_id),),
        ).fetchall()
    return _video_dict(rows[0]) if rows else None


def update_video(video_id: int, data: dict) -> Optional[dict]:
    sets = []
    params: list = []
    mapping = {
        "title": "title",
        "video_path": "video_path",
        "video": "video_path",
        "poster_path": "poster_path",
        "poster": "poster_path",
    }
    for src, col in mapping.items():
        if src in data:
            sets.append(f"{col} = %s")
            params.append(str(data.get(src) or ""))
    if "media_id" in data:
        mid = data.get("media_id")
        sets.append("media_id = %s")
        params.append(int(mid) if mid else None)
    if "is_active" in data:
        sets.append("is_active = %s")
        params.append(bool(data.get("is_active")))
    if not sets:
        return get_video(video_id)
    sets.append("updated_at = NOW()")
    params.append(int(video_id))
    with get_connection() as conn:
        with conn.transaction():
            conn.execute(
                f"UPDATE home_videos SET {', '.join(sets)} WHERE id = %s",
                tuple(params),
            )
    return get_video(video_id)


def delete_video(video_id: int) -> bool:
    with get_connection() as conn:
        with conn.transaction():
            cur = conn.execute(
                "DELETE FROM home_videos WHERE id = %s", (int(video_id),)
            )
    return cur.rowcount > 0


def reorder_videos(ids: list[int]) -> list[dict]:
    clean = [int(v) for v in (ids or [])]
    with get_connection() as conn:
        with conn.transaction():
            for order, video_id in enumerate(clean):
                conn.execute(
                    "UPDATE home_videos SET sort_order = %s, updated_at = NOW() WHERE id = %s",
                    (order, video_id),
                )
    return list_videos()


def get_home() -> dict:
    """Публичный контент главной: активные слайды с карточками."""
    with get_connection() as conn:
        slides = _fetch_slides(conn, only_active=True)
        promos = _fetch_promos(conn, only_active=True)
        videos = _fetch_videos(conn, only_active=True)

    if any(slide.get("kind") == "geo" for slide in slides):
        from backend.services.home_geo_service import get_public_geo

        geo = get_public_geo()
        for slide in slides:
            if slide.get("kind") == "geo":
                slide["geo"] = geo

    return {"slides": slides, "promos": promos, "videos": videos}


# ---------------------------------------------------------------- админка


def list_slides() -> list[dict]:
    with get_connection() as conn:
        return _fetch_slides(conn, only_active=False, include_code=True)


_PREVIEW_TABLE_READY = False


def _ensure_preview_table() -> None:
    """Лениво создать таблицу временного кода (идемпотентно)."""
    global _PREVIEW_TABLE_READY

    if _PREVIEW_TABLE_READY:
        return

    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS home_slide_previews (
                slide_id BIGINT PRIMARY KEY,
                code TEXT NOT NULL,
                updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )

    _PREVIEW_TABLE_READY = True


def set_preview_code(slide_id: int, code: str) -> None:
    """Сохранить временный код для живого предпросмотра в админке."""
    _ensure_preview_table()

    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO home_slide_previews (slide_id, code, updated_at)
            VALUES (%s, %s, NOW())
            ON CONFLICT (slide_id) DO UPDATE
            SET code = EXCLUDED.code, updated_at = NOW()
            """,
            (int(slide_id), str(code or "")),
        )


def get_preview_code(slide_id: int) -> Optional[str]:
    """Временный код предпросмотра, если редактор его записал."""
    _ensure_preview_table()

    with get_connection() as conn:
        row = conn.execute(
            "SELECT code FROM home_slide_previews WHERE slide_id = %s",
            (int(slide_id),),
        ).fetchone()

    return str(row[0]) if row else None


def clear_preview_code(slide_id: int) -> None:
    """Удалить временный код после сохранения слайда."""
    _ensure_preview_table()

    with get_connection() as conn:
        conn.execute(
            "DELETE FROM home_slide_previews WHERE slide_id = %s",
            (int(slide_id),),
        )


def get_slide_code(
    slide_id: int,
    *,
    require_active: bool = True,
) -> Optional[str]:
    """HTML-код баннера слайда (для sandbox-iframe).

    Публично отдаём только активные слайды — как и /api/home. Админский
    предпросмотр запрашивает код и у скрытого слайда.
    """
    where_active = " AND is_active = TRUE" if require_active else ""

    with get_connection() as conn:
        row = conn.execute(
            f"""
            SELECT code FROM home_slides
            WHERE id = %s{where_active}
            """,
            (int(slide_id),),
        ).fetchone()

    if not row or not row[0]:
        return None

    return str(row[0])


def _next_slide_order(conn) -> int:
    row = conn.execute(
        "SELECT COALESCE(MAX(sort_order), -1) + 1 FROM home_slides"
    ).fetchone()
    return int(row[0]) if row else 0


def _next_item_order(conn, slide_id: int) -> int:
    row = conn.execute(
        "SELECT COALESCE(MAX(sort_order), -1) + 1 FROM home_slide_items "
        "WHERE slide_id = %s",
        (slide_id,),
    ).fetchone()
    return int(row[0]) if row else 0


def reorder_slides(ids: list[int]) -> list[dict]:
    """Задать порядок слайдов по списку id (первый — самый верхний)."""
    clean = [int(value) for value in (ids or [])]
    with get_connection() as conn:
        with conn.transaction():
            for order, slide_id in enumerate(clean):
                conn.execute(
                    "UPDATE home_slides SET sort_order = %s, updated_at = NOW() "
                    "WHERE id = %s",
                    (order, slide_id),
                )
    return list_slides()


def reorder_items(ids: list[int], slide_id: int | None = None) -> list[dict]:
    """Задать порядок карточек внутри слайда."""
    clean = [int(value) for value in (ids or [])]
    with get_connection() as conn:
        with conn.transaction():
            for order, item_id in enumerate(clean):
                if slide_id is None:
                    conn.execute(
                        "UPDATE home_slide_items SET sort_order = %s WHERE id = %s",
                        (order, item_id),
                    )
                else:
                    conn.execute(
                        "UPDATE home_slide_items SET sort_order = %s "
                        "WHERE id = %s AND slide_id = %s",
                        (order, item_id, int(slide_id)),
                    )
    return list_slides()


def create_slide(data: dict) -> dict:
    values = {field: str(data.get(field) or "") for field in _SLIDE_FIELDS}
    values["button_url"] = clean_cms_url(values["button_url"])
    values["code"] = _clean_code(values["code"])
    is_hero = bool(data.get("is_hero"))
    kind = str(data.get("kind") or ("hero" if is_hero else "text"))

    with get_connection() as conn:
        with conn.transaction():
            order = _next_slide_order(conn)

            row = conn.execute(
                """
                INSERT INTO home_slides
                    (sort_order, is_hero, kind, title, text,
                     button_label, button_url, image_path, code)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    order,
                    is_hero,
                    kind,
                    values["title"],
                    values["text"],
                    values["button_label"],
                    values["button_url"],
                    values["image_path"],
                    values["code"],
                ),
            ).fetchone()

            new_id = row[0]

            if is_hero:
                # Верхний слайд только один.
                conn.execute(
                    "UPDATE home_slides SET is_hero = FALSE WHERE id <> %s",
                    (new_id,),
                )

    return get_slide(new_id)


def get_slide(slide_id: int) -> Optional[dict]:
    with get_connection() as conn:
        slides = _fetch_slides(
            conn, only_active=False, include_code=True
        )

    for slide in slides:
        if slide["id"] == int(slide_id):
            return slide

    return None


def update_slide(slide_id: int, data: dict) -> Optional[dict]:
    sets = []
    params: list = []

    for field in _SLIDE_FIELDS:
        if field in data:
            value = str(data.get(field) or "")
            if field == "button_url":
                value = clean_cms_url(value)
            elif field == "code":
                value = _clean_code(value)
            sets.append(f"{field} = %s")
            params.append(value)

    with get_connection() as conn:
        with conn.transaction():
            if "kind" in data:
                sets.append("kind = %s")
                params.append(str(data.get("kind") or "text"))

            if "is_hero" in data:
                sets.append("is_hero = %s")
                params.append(bool(data.get("is_hero")))

            if "is_active" in data:
                sets.append("is_active = %s")
                params.append(bool(data.get("is_active")))

            if sets:
                sets.append("updated_at = NOW()")
                params.append(int(slide_id))
                conn.execute(
                    f"UPDATE home_slides SET {', '.join(sets)} WHERE id = %s",
                    tuple(params),
                )

            if data.get("is_hero"):
                conn.execute(
                    "UPDATE home_slides SET is_hero = FALSE WHERE id <> %s",
                    (int(slide_id),),
                )

    return get_slide(slide_id)


def delete_slide(slide_id: int) -> bool:
    with get_connection() as conn:
        with conn.transaction():
            cur = conn.execute(
                "DELETE FROM home_slides WHERE id = %s", (int(slide_id),)
            )

    return cur.rowcount > 0


def create_item(slide_id: int, data: dict) -> Optional[dict]:
    values = {field: str(data.get(field) or "") for field in _ITEM_FIELDS}
    values["button_url"] = clean_cms_url(values["button_url"])
    values["button2_url"] = clean_cms_url(values["button2_url"])

    with get_connection() as conn:
        with conn.transaction():
            order = _next_item_order(conn, int(slide_id))

            row = conn.execute(
                """
                INSERT INTO home_slide_items
                    (slide_id, sort_order, title, text, eyebrow, slogan,
                     button_label, button_url, button2_label, button2_url,
                     image_path, extra)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    int(slide_id),
                    order,
                    values["title"],
                    values["text"],
                    values["eyebrow"],
                    values["slogan"],
                    values["button_label"],
                    values["button_url"],
                    values["button2_label"],
                    values["button2_url"],
                    values["image_path"],
                    values["extra"],
                ),
            ).fetchone()

    return get_item(row[0])


def get_item(item_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, slide_id, sort_order, title, text,
                   eyebrow, slogan, button_label, button_url,
                   button2_label, button2_url, image_path, extra, is_active
            FROM home_slide_items WHERE id = %s
            """,
            (int(item_id),),
        ).fetchone()

    return _item_dict(row) if row else None


def update_item(item_id: int, data: dict) -> Optional[dict]:
    sets = []
    params: list = []

    for field in _ITEM_FIELDS:
        if field in data:
            value = str(data.get(field) or "")
            if field in {"button_url", "button2_url"}:
                value = clean_cms_url(value)
            sets.append(f"{field} = %s")
            params.append(value)

    if "is_active" in data:
        sets.append("is_active = %s")
        params.append(bool(data.get("is_active")))

    if not sets:
        return get_item(item_id)

    params.append(int(item_id))

    with get_connection() as conn:
        with conn.transaction():
            conn.execute(
                f"UPDATE home_slide_items SET {', '.join(sets)} WHERE id = %s",
                tuple(params),
            )

    return get_item(item_id)


def delete_item(item_id: int) -> bool:
    with get_connection() as conn:
        with conn.transaction():
            cur = conn.execute(
                "DELETE FROM home_slide_items WHERE id = %s", (int(item_id),)
            )

    return cur.rowcount > 0


# ---------------------------------------------------------------- кнопки


def _next_button_order(conn, slide_id: int, item_id) -> int:
    if item_id is None:
        row = conn.execute(
            "SELECT COALESCE(MAX(sort_order), -1) + 1 FROM home_slide_buttons "
            "WHERE slide_id = %s AND item_id IS NULL",
            (slide_id,),
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT COALESCE(MAX(sort_order), -1) + 1 FROM home_slide_buttons "
            "WHERE item_id = %s",
            (item_id,),
        ).fetchone()

    return int(row[0]) if row else 0


def get_button(button_id: int) -> Optional[dict]:
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT id, slide_id, item_id, sort_order, label, url, variant, is_active
            FROM home_slide_buttons WHERE id = %s
            """,
            (int(button_id),),
        ).fetchone()

    return _button_dict(row) if row else None


def create_button(slide_id: int, data: dict, item_id=None) -> Optional[dict]:
    label = str(data.get("label") or "").strip()
    url = clean_cms_url(data.get("url"))
    variant = str(data.get("variant") or "primary").strip()

    if variant not in BUTTON_VARIANTS:
        variant = "primary"

    with get_connection() as conn:
        with conn.transaction():
            order = _next_button_order(conn, int(slide_id), item_id)

            row = conn.execute(
                """
                INSERT INTO home_slide_buttons
                    (slide_id, item_id, sort_order, label, url, variant)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id
                """,
                (int(slide_id), item_id, order, label, url, variant),
            ).fetchone()

    return get_button(row[0])


def update_button(button_id: int, data: dict) -> Optional[dict]:
    sets = []
    params: list = []

    for field in _BUTTON_FIELDS:
        if field in data:
            value = str(data.get(field) or "")

            if field == "url":
                value = clean_cms_url(value)
            elif field == "variant" and value not in BUTTON_VARIANTS:
                value = "primary"

            sets.append(f"{field} = %s")
            params.append(value)

    if "is_active" in data:
        sets.append("is_active = %s")
        params.append(bool(data.get("is_active")))

    if not sets:
        return get_button(button_id)

    sets.append("updated_at = NOW()")
    params.append(int(button_id))

    with get_connection() as conn:
        with conn.transaction():
            conn.execute(
                f"UPDATE home_slide_buttons SET {', '.join(sets)} WHERE id = %s",
                tuple(params),
            )

    return get_button(button_id)


def delete_button(button_id: int) -> bool:
    with get_connection() as conn:
        with conn.transaction():
            cur = conn.execute(
                "DELETE FROM home_slide_buttons WHERE id = %s", (int(button_id),)
            )

    return cur.rowcount > 0


# ---------------------------------------------------------------- форма подписки


def create_feedback(data: dict) -> dict:
    name = str(data.get("name") or "").strip()[:200]
    phone = str(data.get("phone") or "").strip()[:80]
    message = str(data.get("message") or "").strip()[:4000]

    if not (name or phone or message):
        raise ValueError("Пустое сообщение")

    with get_connection() as conn:
        with conn.transaction():
            row = conn.execute(
                """
                INSERT INTO site_feedback (name, phone, message)
                VALUES (%s, %s, %s)
                RETURNING id, created_at
                """,
                (name, phone, message),
            ).fetchone()

    feedback = {
        "id": row[0],
        "created_at": row[1].isoformat() if row[1] else None,
        "name": name,
        "phone": phone,
        "message": message,
    }

    try:
        from backend.services.requests_service import notify_new_feedback

        feedback["notify"] = notify_new_feedback(feedback)
    except Exception as exc:  # noqa: BLE001 — уведомление не ломает форму
        feedback["notify"] = {"sent": False, "reason": str(exc)}

    return feedback


def list_feedback() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, name, phone, message, created_at
            FROM site_feedback
            ORDER BY id DESC
            LIMIT 200
            """
        ).fetchall()

    return [
        {
            "id": r[0],
            "name": r[1] or "",
            "phone": r[2] or "",
            "message": r[3] or "",
            "created_at": r[4].isoformat() if r[4] else None,
        }
        for r in rows
    ]


def delete_feedback(feedback_id: int) -> bool:
    with get_connection() as conn:
        with conn.transaction():
            cur = conn.execute(
                "DELETE FROM site_feedback WHERE id = %s", (int(feedback_id),)
            )

    return cur.rowcount > 0
