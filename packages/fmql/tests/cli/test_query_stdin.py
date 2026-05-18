from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from fmql.cli.main import app


def _write_ws(root: Path) -> None:
    (root / "tasks").mkdir(parents=True, exist_ok=True)
    (root / "tasks" / "a.md").write_text(
        "---\nstatus: active\npriority: 3\n---\nbody\n", encoding="utf-8"
    )
    (root / "tasks" / "b.md").write_text(
        "---\nstatus: done\npriority: 1\n---\nbody\n", encoding="utf-8"
    )
    (root / "tasks" / "c.md").write_text(
        "---\nstatus: active\npriority: 1\n---\nbody\n", encoding="utf-8"
    )


def test_query_stdin_emits_same_ids_round_trip(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    first = runner.invoke(
        app, ["query", "MATCH (t) RETURN t", "-w", str(tmp_path), "--format", "paths"]
    )
    assert first.exit_code == 0, first.output
    piped = first.stdout

    second = runner.invoke(app, ["query", "-", "-w", str(tmp_path)], input=piped)
    assert second.exit_code == 0, second.output
    out_lines = sorted(ln for ln in second.stdout.splitlines() if ln.strip())
    assert out_lines == sorted(ln for ln in piped.splitlines() if ln.strip())
    assert out_lines == ["tasks/a.md", "tasks/b.md", "tasks/c.md"]


def test_query_stdin_round_trip_independent_of_cwd(tmp_path: Path, monkeypatch):
    _write_ws(tmp_path)
    runner = CliRunner()
    monkeypatch.chdir(tmp_path / "tasks")
    first = runner.invoke(
        app, ["query", "MATCH (t) RETURN t", "-w", str(tmp_path), "--format", "paths"]
    )
    assert first.exit_code == 0, first.output

    monkeypatch.chdir(tmp_path.parent)
    second = runner.invoke(app, ["query", "-", "-w", str(tmp_path)], input=first.stdout)
    assert second.exit_code == 0, second.output
    out_lines = sorted(ln for ln in second.stdout.splitlines() if ln.strip())
    assert out_lines == ["tasks/a.md", "tasks/b.md", "tasks/c.md"]


def test_query_stdin_accepts_absolute_paths_inside_workspace(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    payload = "\n".join(
        [
            str(tmp_path / "tasks" / "a.md"),
            str(tmp_path / "tasks" / "c.md"),
        ]
    )
    result = runner.invoke(app, ["query", "-", "-w", str(tmp_path)], input=payload + "\n")
    assert result.exit_code == 0, result.output
    out_lines = sorted(ln for ln in result.stdout.splitlines() if ln.strip())
    assert out_lines == ["tasks/a.md", "tasks/c.md"]


def test_query_stdin_skips_blanks_and_comments(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    payload = "tasks/a.md\n\n# pulled from sprint-3\ntasks/c.md\n"
    result = runner.invoke(app, ["query", "-", "-w", str(tmp_path)], input=payload)
    assert result.exit_code == 0, result.output
    out_lines = sorted(ln for ln in result.stdout.splitlines() if ln.strip())
    assert out_lines == ["tasks/a.md", "tasks/c.md"]


def test_query_stdin_empty_emits_nothing(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(app, ["query", "-", "-w", str(tmp_path)], input="")
    assert result.exit_code == 0, result.output
    assert result.stdout.strip() == ""


def test_query_stdin_outside_workspace_errors_cleanly(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    outside = tmp_path.parent / "alien.md"
    result = runner.invoke(app, ["query", "-", "-w", str(tmp_path)], input=f"{outside}\n")
    assert result.exit_code == 2
    assert "outside workspace" in (result.stderr or result.output)


def test_query_stdin_missing_packet_silently_dropped(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    payload = "tasks/a.md\ntasks/ghost.md\n"
    result = runner.invoke(app, ["query", "-", "-w", str(tmp_path)], input=payload)
    assert result.exit_code == 0, result.output
    out_lines = sorted(ln for ln in result.stdout.splitlines() if ln.strip())
    assert out_lines == ["tasks/a.md"]


def test_query_stdin_format_json(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    payload = "tasks/a.md\n"
    result = runner.invoke(
        app, ["query", "-", "-w", str(tmp_path), "--format", "json"], input=payload
    )
    assert result.exit_code == 0, result.output
    rows = [json.loads(ln) for ln in result.stdout.splitlines() if ln.strip()]
    assert len(rows) == 1
    assert rows[0]["id"] == "tasks/a.md"
    assert rows[0]["frontmatter"]["status"] == "active"


def test_query_stdin_limit_caps_output(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    payload = "tasks/a.md\ntasks/b.md\ntasks/c.md\n"
    result = runner.invoke(app, ["query", "-", "-w", str(tmp_path), "--limit", "2"], input=payload)
    assert result.exit_code == 0, result.output
    lines = [ln for ln in result.stdout.splitlines() if ln.strip()]
    assert len(lines) == 2


def test_query_stdin_chains_with_follow(tmp_path: Path):
    (tmp_path / "a.md").write_text("---\nuuid: a\nblocked_by: b\n---\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("---\nuuid: b\n---\n", encoding="utf-8")
    runner = CliRunner()
    result = runner.invoke(
        app,
        ["query", "-", "-w", str(tmp_path), "--follow", "blocked_by", "--resolver", "uuid"],
        input="a.md\n",
    )
    assert result.exit_code == 0, result.output
    lines = [ln for ln in result.stdout.splitlines() if ln.strip()]
    assert lines == ["b.md"]
