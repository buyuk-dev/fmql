"""--fast: every command that reads or writes files reads, and writes, on the
fast path. Reads give the same results; a write keeps no formatting."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner, Result

from fmql.cli.main import app

NOTE = "---\ntitle: 'Quoted'  # keep\ntags: [a, b]\nn: 0x1F\nlink: '[[other]]'\n---\nbody\n"
COMMANDS = [
    "query",
    "update",
    "describe",
    "subgraph",
    "search",
    "index",
    "serialize",
    "deserialize",
]


def _workspace(tmp_path: Path) -> Path:
    (tmp_path / "note.md").write_text(NOTE, encoding="utf-8")
    (tmp_path / "other.md").write_text("---\ntitle: Other\n---\n", encoding="utf-8")
    return tmp_path


def _run(*args: str) -> Result:
    return CliRunner().invoke(app, list(args))


@pytest.mark.parametrize("command", COMMANDS)
def test_every_command_that_reads_or_writes_files_takes_fast(command: str) -> None:
    result = _run(command, "--help")
    assert result.exit_code == 0, result.output
    assert "--fast" in result.output


@pytest.mark.parametrize(
    "args",
    [
        ["query", "MATCH (n) RETURN n", "--format", "json"],
        ["query", "MATCH (n) WHERE n.n = 31 RETURN n.title"],
        ["subgraph", "MATCH (n) RETURN n", "--follow", "link", "--format", "cytoscape"],
        ["search", "Quoted"],
        ["describe"],
    ],
    ids=["query", "query where", "subgraph", "search", "describe"],
)
def test_fast_read_gives_the_same_output(tmp_path: Path, args: list[str]) -> None:
    ws = str(_workspace(tmp_path))
    default = _run(*args, "-w", ws)
    fast = _run(*args, "-w", ws, "--fast")
    assert default.exit_code == fast.exit_code == 0, (default.output, fast.output)
    assert default.stdout == fast.stdout != ""


def test_serialize_fast_reads_the_header_as_plain_values(tmp_path: Path) -> None:
    note = str(_workspace(tmp_path) / "note.md")
    header = "header:\n  title: {}\n  tags:\n    - a\n    - b\n  n: {}\n  link: '[[other]]'\n"
    body = "body: |\n  body\n"

    default = _run("serialize", note, "-w", str(tmp_path), "--format", "yaml")
    fast = _run("serialize", note, "-w", str(tmp_path), "--format", "yaml", "--fast")
    assert default.stdout == header.format("'Quoted'", "0x1F") + body
    assert fast.stdout == header.format("Quoted", "31") + body

    json_default = _run("serialize", note, "-w", str(tmp_path))
    json_fast = _run("serialize", note, "-w", str(tmp_path), "--fast")
    assert json_default.stdout == json_fast.stdout


def test_update_without_fast_keeps_formatting_and_fast_does_not(tmp_path: Path) -> None:
    ws = str(_workspace(tmp_path))
    note = tmp_path / "note.md"
    result = _run("update", "MATCH (n:note) SET n.done = true", "-w", ws, "--yes")
    assert result.exit_code == 0, result.output
    assert note.read_text(encoding="utf-8") == NOTE.replace(
        "\n---\nbody", "\ndone: true\n---\nbody"
    )

    result = _run("update", "MATCH (n:note) SET n.done = false", "-w", ws, "--yes", "--fast")
    assert result.exit_code == 0, result.output
    assert note.read_text(encoding="utf-8") == (
        "---\ntitle: Quoted\ntags:\n- a\n- b\nn: 31\nlink: '[[other]]'\ndone: false\n---\nbody\n"
    )
