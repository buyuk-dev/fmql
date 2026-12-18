from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from fmql.cli.main import app
from fmql.search import SearchHit


def _write_ws(root: Path) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "a.md").write_text("---\nowner: alice\n---\nSpec review.\n", encoding="utf-8")
    (root / "b.md").write_text("---\nowner: bob\n---\nSecond body.\n", encoding="utf-8")


def test_search_paths_default(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(app, ["search", "spec", "--workspace", str(tmp_path)])
    assert result.exit_code == 0, result.output
    lines = [ln for ln in result.stdout.splitlines() if ln.strip()]
    assert lines == ["a.md"]


def test_search_json_format(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app, ["search", "alice", "--workspace", str(tmp_path), "--format", "json"]
    )
    assert result.exit_code == 0, result.output
    rows = [json.loads(ln) for ln in result.stdout.splitlines() if ln.strip()]
    assert rows == [{"id": "a.md", "score": 1.0, "snippet": None}]


def test_search_rows_format(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app, ["search", "alice", "--workspace", str(tmp_path), "--format", "rows"]
    )
    assert result.exit_code == 0, result.output
    lines = [ln for ln in result.stdout.splitlines() if ln.strip()]
    assert lines == ["a.md\t1.000000\t"]


def test_search_k_limits_results(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(app, ["search", "body", "--workspace", str(tmp_path), "-k", "1"])
    assert result.exit_code == 0, result.output
    lines = [ln for ln in result.stdout.splitlines() if ln.strip()]
    assert len(lines) == 1


def test_search_defaults_workspace_to_cwd(tmp_path: Path, monkeypatch):
    _write_ws(tmp_path)
    monkeypatch.chdir(tmp_path)
    runner = CliRunner()
    result = runner.invoke(app, ["search", "spec"])
    assert result.exit_code == 0, result.output
    lines = [ln for ln in result.stdout.splitlines() if ln.strip()]
    assert lines == ["a.md"]


def test_search_short_w_flag(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(app, ["search", "spec", "-w", str(tmp_path)])
    assert result.exit_code == 0, result.output
    lines = [ln for ln in result.stdout.splitlines() if ln.strip()]
    assert lines == ["a.md"]


def test_search_unknown_backend_errors(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(app, ["search", "x", "--workspace", str(tmp_path), "--backend", "nope"])
    assert result.exit_code == 2


def test_search_option_parsing(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "search",
            "Spec",
            "--workspace",
            str(tmp_path),
            "--option",
            "case_sensitive=true",
        ],
    )
    assert result.exit_code == 0, result.output
    lines = [ln for ln in result.stdout.splitlines() if ln.strip()]
    assert lines == ["a.md"]


def test_search_option_invalid_format(tmp_path: Path):
    _write_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app, ["search", "x", "--workspace", str(tmp_path), "--option", "malformed"]
    )
    assert result.exit_code == 2


# ---------- an index backend ----------


def _search(*args: str):
    return CliRunner().invoke(app, ["search", "needle", "--backend", "fake-index", *args])


def test_search_index_passes_location_and_k(fake_index):
    result = _search("--index", "LOC", "-k", "3")
    assert result.exit_code == 0, result.output
    assert fake_index.calls == [("query", "LOC")]
    assert fake_index.queries == [{"text": "needle", "location": "LOC", "k": 3, "options": {}}]


def test_search_workspace_uses_the_default_location(tmp_path: Path, fake_index):
    _write_ws(tmp_path)
    root = tmp_path.resolve()
    result = _search("-w", str(tmp_path))
    assert result.exit_code == 0, result.output
    assert fake_index.calls == [
        ("default_location", str(root)),
        ("query", str(root / ".fake-index")),
    ]
    assert [q["k"] for q in fake_index.queries] == [10]


def test_search_index_without_location_or_workspace_exits_2(fake_index):
    result = _search()
    assert result.exit_code == 2
    assert result.stderr == (
        "error: backend 'fake-index' is indexed; pass --index LOCATION "
        "or --workspace (for the backend to derive a default location)\n"
    )
    assert fake_index.calls == []


_HITS = [
    SearchHit(packet_id="b.md", score=0.75, snippet="first\tline\nsecond"),
    SearchHit(packet_id="a.md", score=0.5),
]


def test_search_index_paths_output(fake_index):
    fake_index.hits = list(_HITS)
    result = _search("--index", "LOC")
    assert result.exit_code == 0, result.output
    assert result.stdout.splitlines() == ["b.md", "a.md"]


def test_search_index_rows_output(fake_index):
    fake_index.hits = list(_HITS)
    result = _search("--index", "LOC", "--format", "rows")
    assert result.exit_code == 0, result.output
    assert result.stdout.splitlines() == [
        "b.md\t0.750000\tfirst line second",
        "a.md\t0.500000\t",
    ]


def test_search_index_json_output(fake_index):
    fake_index.hits = list(_HITS)
    result = _search("--index", "LOC", "--format", "json")
    assert result.exit_code == 0, result.output
    assert [json.loads(ln) for ln in result.stdout.splitlines()] == [
        {"id": "b.md", "score": 0.75, "snippet": "first\tline\nsecond"},
        {"id": "a.md", "score": 0.5, "snippet": None},
    ]
