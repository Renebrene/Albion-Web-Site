"""Переименовать пункт меню «Направления» в «Деятельность».

Меняет подпись пункта главного меню, ведущего на /napravleniya.
Идемпотентна. Запуск:
  .venv/bin/python -m backend.migrations.migrate_menu_activity
"""
from backend.services.data_service import PROJECT_DIR, get_connection, load_env_file


load_env_file(PROJECT_DIR / ".env")


def run() -> None:
    print("ALBION · Миграция: пункт меню «Направления» → «Деятельность»")

    with get_connection() as conn:
        with conn.transaction():
            cur = conn.execute(
                """
                UPDATE site_menu_items
                SET label = 'ДЕЯТЕЛЬНОСТЬ', updated_at = NOW()
                WHERE url = '/napravleniya'
                  AND label <> 'ДЕЯТЕЛЬНОСТЬ'
                """
            )
            print(f"  → Обновлено пунктов меню: {cur.rowcount}")

    print("COMMIT: миграция завершена.")


if __name__ == "__main__":
    run()
