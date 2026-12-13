"""Учёт применённых миграций схемы.

Миграции в ``backend/migrations/`` идемпотентны и исторически запускались
вручную (``python -m backend.migrations.migrate_chat`` и т.п.), поэтому не было
видно, какие из них уже применены к базе. Раннер ведёт реестр в таблице
``schema_migrations`` и запускает только новые миграции.

Команды:
    --list      показать миграции и их статус (по умолчанию)
    --pending   показать только не применённые
    --baseline  отметить все текущие миграции применёнными (ничего не запуская)
    --apply     запустить не применённые по порядку имени

Миграция считается применённой, если её имя есть в ``schema_migrations``.
При запуске сохраняется md5 файла: если после применения файл изменили,
``--list`` предупредит об этом.

Точка входа миграции: функция ``run()``, а если её нет — ``main()``.
Модули без обеих (например, утилита конвертации) в очередь не попадают.

Запуск:
    .venv/bin/python scripts/migrate.py --list
    .venv/bin/python scripts/migrate.py --baseline
    .venv/bin/python scripts/migrate.py --apply
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import sys
import time
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(PROJECT_DIR))

from backend.services.data_service import get_connection  # noqa: E402

MIGRATIONS_DIR = PROJECT_DIR / "backend" / "migrations"
MODULE_PREFIX = "backend.migrations."


def migration_files() -> list[Path]:
    """Файлы миграций в алфавитном порядке (служебные и кэш пропускаются)."""
    return sorted(
        path
        for path in MIGRATIONS_DIR.glob("*.py")
        if not path.name.startswith("_")
    )


def checksum(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def ensure_table() -> None:
    """Создать реестр, если его ещё нет."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                name TEXT PRIMARY KEY,
                checksum TEXT NOT NULL DEFAULT '',
                applied_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            )
            """
        )


def applied_map() -> dict[str, str]:
    """Имя миграции → сохранённый md5."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT name, checksum FROM schema_migrations"
        ).fetchall()
    return {row[0]: row[1] for row in rows}


def entrypoint(module) -> tuple[str, object] | None:
    """Имя и функция точки входа миграции (run или main)."""
    for name in ("run", "main"):
        func = getattr(module, name, None)
        if callable(func):
            return name, func
    return None


def print_list(applied: dict[str, str], *, pending_only: bool = False) -> int:
    files = migration_files()
    pending = 0

    for path in files:
        stem = path.stem
        module = importlib.import_module(MODULE_PREFIX + stem)

        if entrypoint(module) is None:
            if not pending_only:
                print(f"  ручная   {stem} (нет run/main)")
            continue

        if stem in applied:
            if pending_only:
                continue
            current = checksum(path)
            note = ""
            if applied[stem] and applied[stem] != current:
                note = "  ⚠ файл изменён после применения"
            print(f"  применена {stem}{note}")
        else:
            pending += 1
            print(f"  ожидает   {stem}")

    print(f"\nВсего миграций: {len(files)}, ожидают запуска: {pending}")
    return pending


def baseline() -> int:
    files = migration_files()
    added = 0

    with get_connection() as conn:
        for path in files:
            result = conn.execute(
                """
                INSERT INTO schema_migrations (name, checksum, applied_at)
                VALUES (%s, %s, NOW())
                ON CONFLICT (name) DO NOTHING
                """,
                (path.stem, checksum(path)),
            )
            added += result.rowcount

    print(f"Отмечено как применённые: {added} (уже были отмечены: {len(files) - added})")
    return 0


def apply_pending() -> int:
    applied = applied_map()
    failures = 0

    for path in migration_files():
        stem = path.stem

        if stem in applied:
            continue

        module = importlib.import_module(MODULE_PREFIX + stem)
        entry = entrypoint(module)

        if entry is None:
            print(f"пропущена: {stem} (нет run/main)")
            continue

        name, func = entry
        print(f"→ {stem} ({name})")
        started = time.monotonic()

        try:
            func()
        except SystemExit as exc:
            if exc.code in (0, None):
                print(f"  завершена: {stem}")
            else:
                failures += 1
                print(f"  ОШИБКА: {stem} (exit {exc.code})")
                break
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"  ОШИБКА: {stem}: {exc}")
            break
        else:
            print(f"  завершена: {stem} ({time.monotonic() - started:.1f} с)")

        with get_connection() as conn:
            conn.execute(
                """
                INSERT INTO schema_migrations (name, checksum, applied_at)
                VALUES (%s, %s, NOW())
                ON CONFLICT (name) DO NOTHING
                """,
                (stem, checksum(path)),
            )

    if failures:
        print("\nЕсть ошибки: исправьте миграцию и повторите (применённые не перезапускаются).")
        return 1

    print("\nВсе миграции применены.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Учёт применённых миграций схемы")
    parser.add_argument("--list", action="store_true", help="все миграции и статус")
    parser.add_argument("--pending", action="store_true", help="только не применённые")
    parser.add_argument("--baseline", action="store_true", help="отметить текущие как применённые")
    parser.add_argument("--apply", action="store_true", help="запустить не применённые")
    args = parser.parse_args()

    ensure_table()

    if args.baseline:
        return baseline()

    if args.apply:
        return apply_pending()

    print_list(applied_map(), pending_only=args.pending)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
