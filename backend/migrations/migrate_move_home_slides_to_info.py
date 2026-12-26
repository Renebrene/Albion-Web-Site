"""Перенос слайдов «Города и районы» и «Светофорные объекты» в «Информацию».

Слайды главной `geo` и `road-banner` теперь живут в закладках страницы
«Информация»: скрываем их на главной, не удаляя данные (geo-контент
подмешивается в закладку `geo`, а код 3D-улицы отдаётся закладке
`traffic-light`).

Идемпотентна. Запуск:
  .venv/bin/python -m backend.migrations.migrate_move_home_slides_to_info
"""
from backend.services.data_service import PROJECT_DIR, get_connection, load_env_file


load_env_file(PROJECT_DIR / ".env")


def run() -> None:
    print("ALBION · Миграция: перенос geo и road-banner из главной в «Информацию»")

    with get_connection() as conn:
        with conn.transaction():
            cur = conn.execute(
                """
                UPDATE home_slides
                SET is_active = FALSE, updated_at = NOW()
                WHERE kind IN ('geo', 'road-banner')
                  AND is_active = TRUE
                """
            )
            print(f"  → Скрыто слайдов главной: {cur.rowcount}")

    print("COMMIT: миграция завершена.")


if __name__ == "__main__":
    run()
