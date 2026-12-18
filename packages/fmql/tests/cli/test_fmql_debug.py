"""With FMQL_DEBUG set, `fmql index` and `fmql search` raise their error; `fmql query` does not."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

from fmql.cli.main import app
from fmql.search import BackendUnavailableError


@pytest.fixture
def failing_index(fake_index, monkeypatch):
    """The fake index backend, failing to build and to query; FMQL_DEBUG unset.

    The error is new for each test, so no traceback is shared between tests: `.error`.
    """
    monkeypatch.delenv("FMQL_DEBUG", raising=False)
    fake_index.error = BackendUnavailableError("embedding model is not installed")
    fake_index.errors.update({"build": fake_index.error, "query": fake_index.error})
    return fake_index


def _index(root: Path, **kwargs):
    args = ["index", "--backend", "fake-index", "-w", str(root), "--out", "LOC"]
    return CliRunner().invoke(app, args, **kwargs)


def _search(root: Path, **kwargs):
    args = ["search", "needle", "--backend", "fake-index", "--index", "LOC"]
    return CliRunner().invoke(app, args, **kwargs)


@pytest.mark.parametrize("run", [_index, _search], ids=["index", "search"])
def test_with_fmql_debug_the_error_is_raised(tmp_path: Path, failing_index, run):
    result = run(tmp_path, env={"FMQL_DEBUG": "1"})
    assert result.exception is failing_index.error
    assert "error:" not in result.stderr


@pytest.mark.parametrize("run", [_index, _search], ids=["index", "search"])
def test_without_fmql_debug_the_error_is_printed(tmp_path: Path, failing_index, run):
    result = run(tmp_path)
    assert result.exit_code == 2
    assert result.stderr == "error: embedding model is not installed\n"


@pytest.mark.parametrize(
    "args, exit_code",
    [
        (["MATCH (t) RETURN t"], 0),
        (["MATCH (t) RETURN"], 2),
        (["MATCH (t) RETURN t", "--search", "x", "--index", "no-such-backend"], 2),
    ],
    ids=["succeeds", "bad-query", "unknown-backend"],
)
def test_query_is_the_same_with_or_without_fmql_debug(tmp_path: Path, monkeypatch, args, exit_code):
    monkeypatch.delenv("FMQL_DEBUG", raising=False)
    (tmp_path / "a.md").write_text("---\nstatus: open\n---\n", encoding="utf-8")
    cmd = ["query", *args, "-w", str(tmp_path)]
    plain = CliRunner().invoke(app, cmd)
    debug = CliRunner().invoke(app, cmd, env={"FMQL_DEBUG": "1"})
    assert plain.exit_code == exit_code
    assert (debug.exit_code, debug.stdout, debug.stderr) == (
        plain.exit_code,
        plain.stdout,
        plain.stderr,
    )
    assert debug.exception is None or isinstance(debug.exception, SystemExit)
