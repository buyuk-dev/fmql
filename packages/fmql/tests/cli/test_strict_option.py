"""--strict: a value shaped like a number or date that is not a valid one
skips its file, instead of being read as text with a warning."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner, Result

from fmql.cli.main import app

BAD = "---\nx: 2024-13-45  # typo\n---\nbad\n"
WARNING = "'2024-13-45' is not a valid number or date"
READING_COMMANDS = [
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
    (tmp_path / "good.md").write_text("---\nx: 1\n---\ngood\n", encoding="utf-8")
    (tmp_path / "bad.md").write_text(BAD, encoding="utf-8")
    return tmp_path


def _run(*args: str, input: str | None = None) -> Result:
    return CliRunner().invoke(app, list(args), input=input)


@pytest.mark.parametrize("command", READING_COMMANDS)
def test_every_command_that_reads_files_takes_strict(command: str) -> None:
    result = _run(command, "--help")
    assert result.exit_code == 0, result.output
    assert "--strict" in result.output


@pytest.mark.parametrize(
    "args",
    [
        ["query", "MATCH (n) RETURN n"],
        ["subgraph", "MATCH (n) RETURN n", "--follow", "x", "--format", "cytoscape"],
        ["search", "x"],
        ["describe"],
    ],
    ids=["query", "subgraph", "search", "describe"],
)
def test_strict_skips_the_file_and_default_reads_it(tmp_path: Path, args: list[str]) -> None:
    ws = str(_workspace(tmp_path))
    with pytest.warns(UserWarning, match=f"bad.md: {WARNING}; read as text"):
        default = _run(*args, "-w", ws)
    with pytest.warns(UserWarning, match=f"skipped bad.md: {WARNING} \\(strict mode\\)"):
        strict = _run(*args, "-w", ws, "--strict")
    assert default.exit_code == strict.exit_code == 0, (default.output, strict.output)
    if args[0] == "describe":
        assert "packets: 2" in default.stdout and "packets: 1" in strict.stdout
    else:
        assert "bad.md" in default.stdout and "bad.md" not in strict.stdout
        assert "good.md" in strict.stdout


def test_update_keeps_invalid_value_as_written_and_strict_leaves_the_file(tmp_path: Path) -> None:
    ws = str(_workspace(tmp_path))
    with pytest.warns(UserWarning, match=WARNING):
        result = _run("update", "MATCH (n) SET n.y = 1", "-w", ws, "--yes", "--strict")
    assert result.exit_code == 0, result.output
    assert (tmp_path / "bad.md").read_text(encoding="utf-8") == BAD

    with pytest.warns(UserWarning, match=WARNING):
        result = _run("update", "MATCH (n) SET n.y = 1", "-w", ws, "--yes")
    assert result.exit_code == 0, result.output
    assert (tmp_path / "bad.md").read_text(encoding="utf-8") == BAD.replace(
        "typo\n", "typo\ny: 1\n"
    )


def test_serialize_reads_invalid_value_as_text_and_strict_refuses(tmp_path: Path) -> None:
    bad = str(_workspace(tmp_path) / "bad.md")
    with pytest.warns(UserWarning, match=WARNING):
        result = _run("serialize", bad, "-w", str(tmp_path))
    assert result.exit_code == 0, result.output
    assert '"x": "2024-13-45"' in result.stdout

    result = _run("serialize", bad, "-w", str(tmp_path), "--strict")
    assert result.exit_code != 0
    assert f"{WARNING} (strict mode)" in result.output


def test_deserialize_reads_invalid_value_as_text_and_strict_refuses() -> None:
    document = "header:\n  x: 2024-13-45\nbody: hi\n"
    with pytest.warns(UserWarning, match=WARNING):
        result = _run("deserialize", "--format", "yaml", input=document)
    assert result.exit_code == 0, result.output
    assert result.stdout == "---\nx: 2024-13-45\n---\nhi"

    result = _run("deserialize", "--format", "yaml", "--strict", input=document)
    assert result.exit_code != 0
    assert f"{WARNING} (strict mode)" in result.output
