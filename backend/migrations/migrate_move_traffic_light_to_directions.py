"""Перенос «Светофорных объектов» из «Информации» в «Деятельность».

Скрывает вкладку traffic-light в info_tabs (публичная «Информация»
её больше не показывает; данные остаются для API/админки).

Идемпотентна. Запуск:
  .venv/bin/python -m backend.migrations.migrate_move_traffic_light_to_directions
"""
from backend.services.data_service import PROJECT_DIR, get_connection, load_env_file

load_env_file(PROJECT_DIR / ".env")


def run() -> None:
    print("ALBION · Миграция: перенос «Светофорных объектов» в «Деятельность»")
    with get_connection() as conn:
        with conn.transaction():
            cur = conn.execute(
                """
                UPDATE info_tabs
                SET is_active = FALSE, updated_at = NOW()
                WHERE kind = 'traffic-light' AND is_active = TRUE
                """
            )
            print(f"  → Скрыто вкладок traffic-light: {cur.rowcount}")
    print("COMMIT: миграция завершена.")


if __name__ == "__main__":
    run()
