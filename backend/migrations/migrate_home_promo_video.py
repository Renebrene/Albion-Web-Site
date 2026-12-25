"""Видео для спецпредложений на главной (помимо фото).

Идемпотентно.
"""
from backend.services.data_service import PROJECT_DIR, get_connection, load_env_file

load_env_file(PROJECT_DIR / ".env")


def run() -> None:
    print("ALBION · Миграция: видео в спецпредложениях")
    with get_connection() as conn:
        with conn.transaction():
            conn.execute("ALTER TABLE home_promos ADD COLUMN IF NOT EXISTS video_path TEXT NOT NULL DEFAULT ''")
            conn.execute("ALTER TABLE home_promos ADD COLUMN IF NOT EXISTS poster_path TEXT NOT NULL DEFAULT ''")
            conn.execute("ALTER TABLE home_promos ADD COLUMN IF NOT EXISTS media_id BIGINT REFERENCES media(id) ON DELETE SET NULL")
    print("COMMIT: home_promos видео-поля готовы.")


if __name__ == "__main__":
    run()
