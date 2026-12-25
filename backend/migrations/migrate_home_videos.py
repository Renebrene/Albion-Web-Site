"""Плейлист видео-заставок для модуля на главной.

Таблица ``home_videos``: ссылка на медиа (видео) + порядок.
Идемпотентно. Запуск:
  .venv/bin/python -m backend.migrations.migrate_home_videos
"""
from backend.services.data_service import PROJECT_DIR, get_connection, load_env_file


load_env_file(PROJECT_DIR / ".env")


def run() -> None:
    print("ALBION · Миграция: видео-заставки главной")

    with get_connection() as conn:
        with conn.transaction():
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS home_videos (
                    id BIGSERIAL PRIMARY KEY,
                    sort_order INTEGER NOT NULL DEFAULT 0,
                    title TEXT NOT NULL DEFAULT '',
                    media_id BIGINT REFERENCES media(id) ON DELETE SET NULL,
                    video_path TEXT NOT NULL DEFAULT '',
                    poster_path TEXT NOT NULL DEFAULT '',
                    is_active BOOLEAN NOT NULL DEFAULT TRUE,
                    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
                    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
                )
                """
            )
            conn.execute(
                "GRANT SELECT, INSERT, UPDATE, DELETE ON home_videos TO albion_app"
            )
            conn.execute(
                "GRANT USAGE, SELECT, UPDATE ON SEQUENCE home_videos_id_seq TO albion_app"
            )

    print("COMMIT: home_videos готова.")


if __name__ == "__main__":
    run()
