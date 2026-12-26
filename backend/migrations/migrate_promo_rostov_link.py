"""Ссылка спецпредложения на список экранов в Ростове-на-Дону.

Если у активного спецпредложения не задана ссылка, проставляем переход
на каталог в режиме списка с фильтром по Ростову-на-Дону.
Идемпотентна. Запуск:
  .venv/bin/python -m backend.migrations.migrate_promo_rostov_link
"""
from backend.services.data_service import PROJECT_DIR, get_connection, load_env_file


load_env_file(PROJECT_DIR / ".env")


ROSTOV_URL = (
    "/vozmozhnosti?city=%D0%A0%D0%BE%D1%81%D1%82%D0%BE%D0%B2-%D0%BD%D0%B0-"
    "%D0%94%D0%BE%D0%BD%D1%83&mode=list"
)


def run() -> None:
    print("ALBION · Миграция: ссылка спецпредложения на экраны Ростова")

    with get_connection() as conn:
        with conn.transaction():
            cur = conn.execute(
                """
                UPDATE home_promos
                SET url = %s, updated_at = NOW()
                WHERE is_active = TRUE
                  AND COALESCE(BTRIM(url), '') = ''
                """,
                (ROSTOV_URL,),
            )
            print(f"  → Обновлено спецпредложений: {cur.rowcount}")

    print("COMMIT: миграция завершена.")


if __name__ == "__main__":
    run()
