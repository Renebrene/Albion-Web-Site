"""Additive migration: index chat_turns.session_id (F9).

The admin chat log filters/stats read ``chat_turns`` by session, but only
``id`` / ``created_at`` / ``selected`` are indexed. On small tables a seq scan
is cheap, but the index removes the growth cliff.

Safe to re-run (``CREATE INDEX IF NOT EXISTS``). Read-only w.r.t. data:
creates an index only, never modifies or deletes rows. Apply explicitly:

    .venv/bin/python -m backend.migrations.migrate_chat_turns_session_index

To undo: ``DROP INDEX IF EXISTS idx_chat_turns_session_id;``
"""
from backend.services.data_service import PROJECT_DIR, get_connection, load_env_file

load_env_file(PROJECT_DIR / ".env")


def run() -> None:
    with get_connection() as conn:
        with conn.transaction():
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_chat_turns_session_id "
                "ON chat_turns (session_id)"
            )


if __name__ == "__main__":
    run()
    print("COMMIT: миграция idx_chat_turns_session_id завершена.")
