"""The fmql skill's semantic reference matches this backend.

Its settings table names every `--option` key, with the commands, variable and
default the backend gives it, and its index command and its pipe from
`fmql search` into `fmql update` run, against the fake LiteLLM of `conftest.py`.
"""

from __future__ import annotations

import re
import shlex
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fmql.cli.main import app
from fmql_semantic.config import (
    _BUILD_KEYS,
    _ENV_MAP,
    _OPT_MAP,
    _QUERY_KEYS,
    Config,
    resolve_config,
)

REFERENCE = (
    Path(__file__).resolve().parents[2] / "fmql" / "skills" / "fmql" / "references" / "semantic.md"
)
TEXT = REFERENCE.read_text(encoding="utf-8")
KIND = {"index": "build", "search": "query"}


def _settings_rows() -> list[list[str]]:
    section = TEXT.split("## Settings", 1)[1].split("\n## ", 1)[0]
    return [
        [cell.strip().strip("`") for cell in line.strip("|").split("|")]
        for line in section.splitlines()
        if line.startswith("| `")
    ]


def _command_line(pattern: str) -> str:
    match = re.search(pattern, TEXT, re.M)
    assert match, f"no line matching {pattern!r} in {REFERENCE}"
    return match.group(0)


def _fmql_args(command: str) -> list[str]:
    tokens = shlex.split(command)
    assert tokens[0] == "fmql"
    return tokens[1:]


def test_settings_table_lists_every_key():
    keys = {row[0] for row in _settings_rows()}
    assert keys == _BUILD_KEYS | _QUERY_KEYS


@pytest.mark.parametrize("row", _settings_rows(), ids=lambda row: row[0])
def test_setting_matches_the_backend(row: list[str]):
    key, variable, commands, default = row[:4]
    assert ("index" in commands) == (key in _BUILD_KEYS)
    assert ("search" in commands) == (key in _QUERY_KEYS)
    field = _OPT_MAP.get(key)
    assert _ENV_MAP.get(variable) == field if variable else field not in _ENV_MAP.values()
    if default.isdigit():
        assert getattr(Config(), field) == int(default)
    if default in ("true", "false"):
        assert getattr(Config(), field) == (default == "true")


@pytest.mark.parametrize("command", ["index", "search"])
def test_option_keys_in_commands_are_accepted(command: str):
    found = re.findall(rf"^fmql {command}\b[^|\n]*", TEXT, re.M)
    options = [opt for line in found for opt in re.findall(r"--option (\w+)=(\S+)", line)]
    for key, value in options:
        resolve_config({"model": "fake/embed", key: value}, kind=KIND[command])


def test_search_to_update_pipe_runs(tmp_path: Path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("FMQL_EMBEDDING_MODEL", "fake/embed")
    notes = tmp_path / "notes"
    notes.mkdir()
    for i, body in enumerate(["migration strategy", "db migration", "lunch", "taxes"] * 2):
        (notes / f"n{i}.md").write_text(f"---\ntype: note\n---\n{body} {i}\n", encoding="utf-8")
    runner = CliRunner()
    if "stdin" not in runner.invoke(app, ["update", "--help"]).output:
        pytest.skip("this fmql has no `fmql update ... -`, which came after 0.3.0")

    index = runner.invoke(app, _fmql_args(_command_line(r"^fmql index --backend semantic -w \S+$")))
    assert index.exit_code == 0, index.output

    search_cmd, update_cmd = _command_line(r"^fmql search .*\| fmql update .*$").split(" | ")
    search = runner.invoke(app, _fmql_args(search_cmd))
    assert search.exit_code == 0, search.output
    hits = set(search.stdout.split())
    assert 0 < len(hits) < 8

    update = runner.invoke(app, _fmql_args(update_cmd), input=search.stdout)
    assert update.exit_code == 0, update.output
    assert set(re.findall(r"^--- a/(\S+)$", update.stdout, re.M)) == hits
    assert all("topic" not in p.read_text(encoding="utf-8") for p in notes.glob("*.md"))
