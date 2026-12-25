"""Размер шрифта для спецпредложений.

Идемпотентно.
"""
from backend.services.data_service import PROJECT_DIR, get_connection, load_env_file

load_env_file(PROJECT_DIR / ".env")


def run() -> None:
    print("ALBION · Миграция: размер шрифта спецпредложений")
    with get_connection() as conn:
        with conn.transaction():
            conn.execute("ALTER TABLE home_promos ADD COLUMN IF NOT EXISTS font_size TEXT NOT NULL DEFAULT 'm'")
    print("COMMIT: home_promos.font_size готов.")


if __name__ == "__main__":
    run()
