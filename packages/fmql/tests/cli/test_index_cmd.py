from __future__ import annotations

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fmql.cli.main import app
from fmql.search import BackendUnavailableError, registry


def test_list_backends_text():
    runner = CliRunner()
    result = runner.invoke(app, ["list-backends"])
    assert result.exit_code == 0, result.output
    assert "grep" in result.stdout
    assert "scan" in result.stdout


def test_list_backends_json():
    runner = CliRunner()
    result = runner.invoke(app, ["list-backends", "--format", "json"])
    assert result.exit_code == 0, result.output
    rows = json.loads(result.stdout)
    names = [r["name"] for r in rows]
    assert "grep" in names
    grep_row = next(r for r in rows if r["name"] == "grep")
    assert grep_row["loaded"] is True
    assert grep_row["kind"] == "scan"


def test_index_rejects_scan_backend(tmp_path: Path):
    (tmp_path / "a.md").write_text("---\n---\nbody\n", encoding="utf-8")
    runner = CliRunner()
    result = runner.invoke(app, ["index", "--backend", "grep", "-w", str(tmp_path)])
    assert result.exit_code == 2
    err = result.stderr if result.stderr else result.output
    assert "scan" in err.lower() or "grep" in err.lower()


def test_index_unknown_backend(tmp_path: Path):
    runner = CliRunner()
    result = runner.invoke(app, ["index", "--backend", "nope", "-w", str(tmp_path)])
    assert result.exit_code == 2


# ---------- a backend that fails as it starts ----------


class _FailsToStart:
    name = "fails-to-start"

    def __init__(self):
        raise RuntimeError("model weights not found")


_FAILS_TO_START_CLASS = f"{__name__}:_FailsToStart"


def test_list_backends_json_shows_a_backend_that_fails_to_start(monkeypatch):
    monkeypatch.setattr(registry, "_cache", {"fails-to-start": _FailsToStart})
    result = CliRunner().invoke(app, ["list-backends", "--format", "json"])
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == [
        {
            "name": "fails-to-start",
            "class": _FAILS_TO_START_CLASS,
            "loaded": False,
            "error": "RuntimeError: model weights not found",
        }
    ]


def test_list_backends_text_shows_a_backend_that_fails_to_start(monkeypatch):
    monkeypatch.setattr(registry, "_cache", {"fails-to-start": _FailsToStart})
    result = CliRunner().invoke(app, ["list-backends"])
    assert result.exit_code == 0, result.output
    assert result.stdout == (
        "fails-to-start\t(unloadable: RuntimeError: model weights not found)"
        f"\t{_FAILS_TO_START_CLASS}\n"
    )


# ---------- building an index ----------


def _write_ws(root: Path) -> Path:
    """Write three packets, in an order that is not their id order."""
    root.mkdir(parents=True, exist_ok=True)
    (root / "c.md").write_text("---\nstatus: open\n---\nC\n", encoding="utf-8")
    (root / "a.md").write_text("---\nstatus: open\n---\nA\n", encoding="utf-8")
    (root / "b.md").write_text("---\nstatus: done\n---\nB\n", encoding="utf-8")
    return root.resolve()


def _index(root: Path, *args: str):
    return CliRunner().invoke(app, ["index", "--backend", "fake-index", "-w", str(root), *args])


def test_index_with_out_reads_that_location_then_builds(tmp_path: Path, fake_index):
    _write_ws(tmp_path)
    result = _index(tmp_path, "--out", "LOC")
    assert result.exit_code == 0, result.output
    assert fake_index.calls == [("parse_location", "LOC"), ("build", "LOC")]


def test_index_without_out_asks_for_the_default_location(tmp_path: Path, fake_index):
    root = _write_ws(tmp_path)
    default = str(root / ".fake-index")
    result = _index(tmp_path)
    assert result.exit_code == 0, result.output
    assert fake_index.calls == [
        ("default_location", str(root)),
        ("parse_location", default),
        ("build", default),
    ]


def test_index_builds_every_document_sorted_by_id(tmp_path: Path, fake_index):
    _write_ws(tmp_path)
    result = _index(tmp_path, "--out", "LOC")
    assert result.exit_code == 0, result.output
    assert [b["ids"] for b in fake_index.builds] == [["a.md", "b.md", "c.md"]]


def test_index_builds_the_documents_the_filter_picks(tmp_path: Path, fake_index):
    _write_ws(tmp_path)
    result = _index(
        tmp_path, "--out", "LOC", "--filter", 'MATCH (t) WHERE t.status = "open" RETURN t'
    )
    assert result.exit_code == 0, result.output
    assert [b["ids"] for b in fake_index.builds] == [["a.md", "c.md"]]


def test_index_passes_no_options_by_default(tmp_path: Path, fake_index):
    _write_ws(tmp_path)
    result = _index(tmp_path, "--out", "LOC")
    assert result.exit_code == 0, result.output
    assert [b["options"] for b in fake_index.builds] == [{}]


def test_index_passes_field_force_and_option_as_options(tmp_path: Path, fake_index):
    _write_ws(tmp_path)
    result = _index(
        tmp_path,
        "--out",
        "LOC",
        "--field",
        "title",
        "--field",
        "body",
        "--force",
        "--option",
        "model=small",
        "--option",
        "batch=8",
    )
    assert result.exit_code == 0, result.output
    assert [b["options"] for b in fake_index.builds] == [
        {"model": "small", "batch": 8, "fields": ["title", "body"], "force": True}
    ]


def test_index_option_wins_over_field_and_force(tmp_path: Path, fake_index):
    _write_ws(tmp_path)
    result = _index(
        tmp_path,
        "--out",
        "LOC",
        "--option",
        "fields=summary",
        "--field",
        "title",
        "--option",
        "force=false",
        "--force",
    )
    assert result.exit_code == 0, result.output
    assert [b["options"] for b in fake_index.builds] == [{"fields": "summary", "force": False}]


def test_index_text_output(tmp_path: Path, fake_index):
    _write_ws(tmp_path)
    result = _index(tmp_path, "--out", "LOC")
    assert result.exit_code == 0, result.output
    assert result.stdout.splitlines() == [
        "indexed 3 packet(s)",
        "skipped 1 packet(s)",
        "removed 2 packet(s)",
        "elapsed 0.250s",
        "location LOC",
    ]


def test_index_json_output(tmp_path: Path, fake_index):
    _write_ws(tmp_path)
    result = _index(tmp_path, "--out", "LOC", "--format", "json")
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == {
        "packets_indexed": 3,
        "packets_skipped": 1,
        "packets_removed": 2,
        "elapsed_seconds": 0.25,
        "location": "LOC",
    }


def test_index_without_out_or_default_location_exits_2(tmp_path: Path, fake_index):
    _write_ws(tmp_path)
    fake_index.has_default = False
    result = _index(tmp_path)
    assert result.exit_code == 2
    assert result.stderr == (
        "error: backend 'fake-index' has no default location; pass --out explicitly\n"
    )
    assert fake_index.builds == []


@pytest.mark.parametrize(
    "method, error",
    [
        ("parse_location", ValueError("not a valid index location: 'LOC'")),
        ("build", BackendUnavailableError("embedding model is not installed")),
    ],
)
def test_index_backend_failure_exits_2_with_its_error(
    tmp_path: Path, fake_index, method: str, error: Exception
):
    _write_ws(tmp_path)
    fake_index.errors[method] = error
    result = _index(tmp_path, "--out", "LOC")
    assert result.exit_code == 2
    assert result.stderr == f"error: {error}\n"
    assert result.stdout == ""
