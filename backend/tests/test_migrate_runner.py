"""Раннер миграций: выбор точки входа и поиск файлов."""

from __future__ import annotations

import importlib.util
import types
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]


def _load_runner():
    spec = importlib.util.spec_from_file_location(
        "migrate_runner", PROJECT_DIR / "scripts" / "migrate.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


runner = _load_runner()


def test_entrypoint_prefers_run_over_main():
    calls = []
    module = types.SimpleNamespace(
        run=lambda: calls.append("run"),
        main=lambda: calls.append("main"),
    )

    name, func = runner.entrypoint(module)
    func()

    assert name == "run"
    assert calls == ["run"]


def test_entrypoint_falls_back_to_main():
    module = types.SimpleNamespace(main=lambda: None)

    name, _func = runner.entrypoint(module)

    assert name == "main"


def test_entrypoint_none_without_entrypoints():
    module = types.SimpleNamespace(convert_file=lambda: None)

    assert runner.entrypoint(module) is None


def test_migration_files_skips_service_files(tmp_path, monkeypatch):
    (tmp_path / "migrate_b.py").write_text("")
    (tmp_path / "migrate_a.py").write_text("")
    (tmp_path / "_helper.py").write_text("")
    monkeypatch.setattr(runner, "MIGRATIONS_DIR", tmp_path)

    names = [path.name for path in runner.migration_files()]

    assert names == ["migrate_a.py", "migrate_b.py"]
