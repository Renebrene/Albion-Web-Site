"""Ротация хранилища импорта конструкций.

Импортёр складывает медиа в
``storage/constructions/imports/<import_key>/{photo,map}/{large,card,thumb}``,
а при обновлении базы чистит папки только тех импортов, которые прошли через
``import_pipeline``. Ручные/прерванные импорты остаются в хранилище навсегда:
строки в ``construction_imports`` и ``construction_media`` на них не ссылаются,
но файлы занимают место.

Скрипт находит такие папки-сироты и (с ``--apply``) удаляет их. Заодно
показывает архивные копии сверх ``KEEP_ARCHIVES`` — их ротацией занимается
импортёр при следующем обновлении, здесь только отчёт.

Активный импорт, импорты со ссылками из БД и архивы в пределах политики
не трогаются.

Запуск:
    .venv/bin/python scripts/rotate_constructions_storage.py          # dry-run
    .venv/bin/python scripts/rotate_constructions_storage.py --apply  # удалить
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_DIR))

from backend.importer.import_pipeline import KEEP_ARCHIVES  # noqa: E402
from backend.services.data_service import get_connection  # noqa: E402
from backend.services.import_archive_service import (  # noqa: E402
    CONSTRUCTIONS_ARCHIVE_ROOT,
)

STORAGE_ROOT = PROJECT_DIR / "storage" / "constructions" / "imports"


def dir_size(path: Path) -> int:
    """Размер файлов каталога в байтах."""
    return sum(
        item.stat().st_size for item in path.rglob("*") if item.is_file()
    )


def human_size(size: int) -> str:
    value = float(size)
    for unit in ("Б", "КБ", "МБ", "ГБ"):
        if value < 1024 or unit == "ГБ":
            return f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} ГБ"


def db_state() -> tuple[set[str], set[str]]:
    """Возвращает (ключи импортов из БД, ключи активного импорта)."""
    with get_connection() as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        known = {
            row[0]
            for row in conn.execute(
                "SELECT import_key FROM construction_imports"
            ).fetchall()
        }
        active = {
            row[0]
            for row in conn.execute(
                "SELECT import_key FROM construction_imports "
                "WHERE status = 'active'"
            ).fetchall()
        }

        # Медиа хранят путь вместе с ключом импорта:
        # storage/constructions/imports/<import_key>/<category>/...
        referenced = {
            row[0]
            for row in conn.execute(
                """
                SELECT DISTINCT split_part(path, '/', 4)
                FROM (
                    SELECT large_path AS path FROM construction_media
                    UNION
                    SELECT card_path FROM construction_media
                    UNION
                    SELECT thumb_path FROM construction_media
                ) paths
                WHERE path LIKE 'storage/constructions/imports/%'
                """
            ).fetchall()
        }
        conn.rollback()

    return known | referenced, active


def find_orphans() -> tuple[list[Path], list[str]]:
    """Папки хранилища без ссылок из БД и ключи активного импорта."""
    keys, active = db_state()

    if not STORAGE_ROOT.exists():
        return [], []

    orphans = [
        path
        for path in sorted(STORAGE_ROOT.iterdir())
        if path.is_dir()
        and not path.name.startswith((".", "_"))
        and path.name not in keys
    ]
    return orphans, sorted(active)


def archive_excess() -> list[Path]:
    """Архивы сверх KEEP_ARCHIVES (сортировка как в импортёре — по mtime)."""
    root = CONSTRUCTIONS_ARCHIVE_ROOT

    if not root.exists():
        return []

    archives = sorted(
        (
            path
            for path in root.iterdir()
            if path.is_dir() and not path.name.startswith("_")
        ),
        key=lambda path: (path.stat().st_mtime, path.name),
        reverse=True,
    )
    return archives[KEEP_ARCHIVES:]


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Ротация хранилища импорта конструкций",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="удалить найденные папки-сироты (без флага — только отчёт)",
    )
    args = parser.parse_args()

    orphans, active = find_orphans()

    print("ALBION · ротация хранилища импорта")
    print(f"хранилище: {STORAGE_ROOT}")
    print(f"активный импорт: {', '.join(active) or '—'}")

    total = 0

    if orphans:
        print("\nПапки-сироты (нет ссылок в БД):")

        for path in orphans:
            size = dir_size(path)
            total += size
            print(f"  {path.name:<32} {human_size(size):>10}")

        print(f"  итого: {human_size(total)}")
    else:
        print("\nПапок-сирот нет.")

    excess = archive_excess()

    if excess:
        print("\nАрхивы сверх политики хранения:")

        for path in excess:
            print(f"  {path.name:<32} {human_size(dir_size(path)):>10}")

        print("  (удаляются импортёром при следующем обновлении базы)")
    else:
        print(f"\nАрхивов сверх KEEP_ARCHIVES={KEEP_ARCHIVES} нет.")

    if not orphans:
        return 0

    if not args.apply:
        print("\nDry-run: ничего не удалено. Повторите с --apply.")
        return 0

    print()

    for path in orphans:
        shutil.rmtree(path)
        print(f"удалено: {path.name}")

    print(f"\nОсвобождено: {human_size(total)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
