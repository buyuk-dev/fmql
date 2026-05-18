from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from fmql.cli.main import app


def _write_ws(root: Path) -> None:
    (root / "tasks").mkdir(parents=True, exist_ok=True)
    (root / "tasks" / "a.md").write_text(
        "---\nstatus: active\npriority: 3\n---\nbody\n", encoding="utf-8"
    )
    (root / "tasks" / "b.md").write_text(
        "---\nstatus: active\npriority: 1\n---\nbody\n", encoding="utf-8"
    )
    (root / "tasks" / "c.md").write_text(
        "---\nstatus: active\npriority: 1\n---\nbody\n", encoding="utf-8"
    )


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_update_stdin_writes_only_listed_packets(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        ["update", 'MATCH (t) SET t.status = "done"', "-", "-w", str(tmp_path), "--yes"],
        input="tasks/a.md\n",
    )
    assert result.exit_code == 0, result.output
    assert "status: done" in _read(tmp_path / "tasks" / "a.md")
    assert "status: active" in _read(tmp_path / "tasks" / "b.md")
    assert "status: active" in _read(tmp_path / "tasks" / "c.md")


def test_update_stdin_intersects_with_where_clause(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    payload = "tasks/a.md\ntasks/b.md\ntasks/c.md\n"
    result = runner.invoke(
        app,
        [
            "update",
            'MATCH (t) WHERE t.priority > 2 SET t.status = "done"',
            "-",
            "-w",
            str(tmp_path),
            "--yes",
        ],
        input=payload,
    )
    assert result.exit_code == 0, result.output
    assert "status: done" in _read(tmp_path / "tasks" / "a.md")
    assert "status: active" in _read(tmp_path / "tasks" / "b.md")
    assert "status: active" in _read(tmp_path / "tasks" / "c.md")


def test_update_without_stdin_marker_still_works(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        ["update", 'MATCH (t) SET t.status = "done"', "-w", str(tmp_path), "--yes"],
    )
    assert result.exit_code == 0, result.output
    assert "status: done" in _read(tmp_path / "tasks" / "a.md")
    assert "status: done" in _read(tmp_path / "tasks" / "b.md")
    assert "status: done" in _read(tmp_path / "tasks" / "c.md")


def test_update_stdin_outside_workspace_errors_cleanly(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    outside = tmp_path.parent / "alien.md"
    result = runner.invoke(
        app,
        ["update", 'MATCH (t) SET t.status = "done"', "-", "-w", str(tmp_path), "--yes"],
        input=f"{outside}\n",
    )
    assert result.exit_code == 2
    msg = result.stderr or result.output
    assert "outside workspace" in msg


def test_update_rejects_non_dash_second_positional(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        ["update", 'MATCH (t) SET t.status = "done"', "garbage", "-w", str(tmp_path), "--yes"],
    )
    assert result.exit_code == 2
    msg = result.stderr or result.output
    assert "garbage" in msg or "unexpected" in msg.lower()


def test_update_stdin_round_trip_with_query(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    select = runner.invoke(
        app,
        [
            "query",
            "MATCH (t) WHERE t.priority > 2 RETURN t",
            "-w",
            str(tmp_path),
            "--format",
            "paths",
        ],
    )
    assert select.exit_code == 0, select.output
    edit = runner.invoke(
        app,
        ["update", 'MATCH (t) SET t.status = "done"', "-", "-w", str(tmp_path), "--yes"],
        input=select.stdout,
    )
    assert edit.exit_code == 0, edit.output
    assert "status: done" in _read(tmp_path / "tasks" / "a.md")
    assert "status: active" in _read(tmp_path / "tasks" / "b.md")
    assert "status: active" in _read(tmp_path / "tasks" / "c.md")


def test_update_stdin_empty_no_writes(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        ["update", 'MATCH (t) SET t.status = "done"', "-", "-w", str(tmp_path), "--yes"],
        input="",
    )
    assert result.exit_code == 0, result.output
    assert "status: active" in _read(tmp_path / "tasks" / "a.md")
    assert "status: active" in _read(tmp_path / "tasks" / "b.md")
    assert "status: active" in _read(tmp_path / "tasks" / "c.md")
