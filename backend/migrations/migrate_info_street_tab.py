"""Отдельная закладка «3D УЛИЦА» для 3D-улицы в разделе «Информация».

Расширяет допустимые типы закладок `info_tabs` значением `street` и
создаёт одноимённую активную закладку, если её ещё нет. Сам код
3D-улицы продолжает храниться в скрытом слайде главной `road-banner`.

Идемпотентна. Запуск:
  .venv/bin/python -m backend.migrations.migrate_info_street_tab
"""
from backend.services.data_service import PROJECT_DIR, get_connection, load_env_file


load_env_file(PROJECT_DIR / ".env")


ALLOWED_KINDS = ("text", "geo", "traffic-light", "street")


def run() -> None:
    print("ALBION · Миграция: закладка «3D УЛИЦА» в разделе «Информация»")

    with get_connection() as conn:
        with conn.transaction():
            row = conn.execute(
                """
                SELECT conname, pg_get_constraintdef(oid)
                FROM pg_constraint
                WHERE conrelid = 'info_tabs'::regclass
                  AND contype = 'c'
                  AND conname LIKE '%kind%'
                """
            ).fetchone()

            if row:
                conname, condef = row
                if "'street'" not in condef:
                    print(f"  → Обновление ограничения {conname}: {condef}")
                    conn.execute(
                        f'ALTER TABLE info_tabs DROP CONSTRAINT "{conname}"'
                    )
                    kinds_sql = ", ".join(f"'{kind}'" for kind in ALLOWED_KINDS)
                    conn.execute(
                        "ALTER TABLE info_tabs "
                        "ADD CONSTRAINT info_tabs_kind_check "
                        f"CHECK (kind IN ({kinds_sql}))"
                    )
                    print("  → Ограничение обновлено")
                else:
                    print("  → Ограничение уже актуально, пропуск")
            else:
                print("  → Ограничение не найдено, таблица возможно не существует")

            existing = conn.execute(
                "SELECT id, title, is_active FROM info_tabs "
                "WHERE kind = 'street' ORDER BY id LIMIT 1"
            ).fetchone()

            if existing:
                print(f"  → Закладка 3D-улицы уже есть: id={existing[0]}")
            else:
                next_order = conn.execute(
                    "SELECT COALESCE(MAX(sort_order), 0) + 10 FROM info_tabs"
                ).fetchone()[0]
                inserted = conn.execute(
                    """
                    INSERT INTO info_tabs
                        (title, kind, content, sort_order, is_active)
                    VALUES ('3D УЛИЦА', 'street', '', %s, TRUE)
                    RETURNING id
                    """,
                    (next_order,),
                ).fetchone()
                print(
                    "  → Добавлена закладка «3D УЛИЦА»: "
                    f"id={inserted[0]}, sort_order={next_order}"
                )

    print("COMMIT: миграция завершена.")


if __name__ == "__main__":
    run()
