from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fmql.cli.main import app
from fmql_semantic import _sqlite

runner = CliRunner()


pytestmark = pytest.mark.usefixtures("embed_model_env")


@pytest.fixture
def ws(write_notes, ws_root: Path) -> Path:
    write_notes(
        {
            "widgets.md": ("Widgets", "Widgets are small."),
            "sprockets.md": ("Sprockets", "Sprockets rotate."),
        }
    )
    return ws_root


def _index(ws: Path):
    return runner.invoke(app, ["index", "--backend", "semantic", "-w", str(ws)])


def _search(ws: Path, *args: str):
    return runner.invoke(app, ["search", "widgets", "--backend", "semantic", "-w", str(ws), *args])


def test_index_writes_the_index_under_the_workspace_and_prints_its_summary(ws):
    result = _index(ws)

    assert result.exit_code == 0, result.output
    assert (ws / ".fmql" / "semantic.db").is_file()
    assert "indexed 2 packet(s)" in result.output
    assert f"location {ws / '.fmql' / 'semantic.db'}" in result.output


def test_search_prints_document_ids(ws):
    _index(ws)

    result = _search(ws)

    assert result.exit_code == 0, result.output
    assert "widgets.md" in result.output.split()


def test_search_json_prints_an_id_a_score_and_an_empty_snippet_per_hit(ws):
    _index(ws)

    result = _search(ws, "-f", "json")

    assert result.exit_code == 0, result.output
    rows = [json.loads(line) for line in result.output.splitlines()]
    assert {row["id"] for row in rows} == {"widgets.md", "sprockets.md"}
    for row in rows:
        assert set(row) == {"id", "score", "snippet"}
        assert isinstance(row["score"], float)
        assert row["snippet"] is None


def test_index_without_a_model_exits_with_code_2_and_says_it_is_missing(ws, monkeypatch):
    monkeypatch.delenv("FMQL_EMBEDDING_MODEL")

    result = _index(ws)

    assert result.exit_code == 2
    assert "missing embedding model" in result.output


def test_search_on_an_index_of_another_format_version_says_to_rebuild(ws):
    _index(ws)
    conn = _sqlite.connect(str(ws / ".fmql" / "semantic.db"))
    conn.execute("UPDATE meta SET value='99' WHERE key='format_version'")
    conn.commit()
    conn.close()

    result = _search(ws)

    assert result.exit_code == 2
    assert "format_version=99" in result.output
    assert "--force" in result.output


def test_search_on_a_missing_index_prints_one_error_line_and_exits_with_code_2(tmp_path):
    missing = tmp_path / "missing.db"

    result = runner.invoke(
        app, ["search", "widgets", "--backend", "semantic", "--index", str(missing)]
    )

    assert result.exit_code == 2
    assert not isinstance(result.exception, FileNotFoundError)
    assert result.output.splitlines() == [f"error: index not found: {missing}"]
