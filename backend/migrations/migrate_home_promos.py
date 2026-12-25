"""Специальные предложения (промо-карточки) для первого слайда главной.

Таблица ``home_promos``: картинка + текст поверх + ссылка.
Идемпотентно. Запуск:
  .venv/bin/python -m backend.migrations.migrate_home_promos
"""
from backend.services.data_service import PROJECT_DIR, get_connection, load_env_file


load_env_file(PROJECT_DIR / ".env")


def run() -> None:
    print("ALBION · Миграция: специальные предложения главной")

    with get_connection() as conn:
        with conn.transaction():
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS home_promos (
                    id BIGSERIAL PRIMARY KEY,
                    sort_order INTEGER NOT NULL DEFAULT 0,
                    title TEXT NOT NULL DEFAULT '',
                    text TEXT NOT NULL DEFAULT '',
                    image_path TEXT NOT NULL DEFAULT '',
                    url TEXT NOT NULL DEFAULT '',
                    is_active BOOLEAN NOT NULL DEFAULT TRUE,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
                """
            )
            conn.execute(
                "GRANT SELECT, INSERT, UPDATE, DELETE ON home_promos TO albion_app"
            )
            conn.execute(
                "GRANT USAGE, SELECT, UPDATE ON SEQUENCE home_promos_id_seq TO albion_app"
            )

    print("COMMIT: home_promos готова.")


if __name__ == "__main__":
    run()
