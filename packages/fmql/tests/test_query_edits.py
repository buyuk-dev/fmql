"""Renaming and toggling fields through a query, and confirming the edit."""

from __future__ import annotations

from pathlib import Path

import pytest

from fmql.query import Query
from fmql.workspace import Workspace


class _FakePrompt:
    """Stands in for the CLI prompt, which reads the terminal."""

    def __init__(self) -> None:
        self.answer = False
        self.calls: list[tuple] = []

    def __call__(self, *args, **kwargs) -> bool:
        self.calls.append((args, kwargs))
        return self.answer


@pytest.fixture(autouse=True)
def prompt(monkeypatch) -> _FakePrompt:
    """Replace the CLI prompt in every test here, so that none opens the terminal."""
    fake = _FakePrompt()
    monkeypatch.setattr("fmql.cli._run.confirm_prompt", fake)
    return fake


@pytest.fixture
def ws(make_workspace) -> Workspace:
    return make_workspace(
        {
            "a.md": {"frontmatter": {"status": "open", "owner": "alice", "done": False}},
            "b.md": {"frontmatter": {"status": "open", "owner": "bob", "done": True}},
            "c.md": {"frontmatter": {"status": "closed", "owner": "carol", "done": False}},
        }
    )


def _texts(ws: Workspace) -> dict[str, str]:
    return {pid: Path(p.abspath).read_text(encoding="utf-8") for pid, p in ws.packets.items()}


def _on_disk(ws: Workspace) -> dict[str, dict]:
    """Each file's frontmatter, read again from disk."""
    return {pid: p.as_plain() for pid, p in Workspace(ws.root).packets.items()}


# ---------- rename ----------


def test_rename_through_query_renames_key_and_keeps_value(ws) -> None:
    report = Query(ws).where(status="open").rename(owner="assignee").apply(confirm=False)

    assert report.written == ["a.md", "b.md"]
    disk = _on_disk(ws)
    assert disk["a.md"] == {"status": "open", "assignee": "alice", "done": False}
    assert disk["b.md"] == {"status": "open", "assignee": "bob", "done": True}
    assert disk["c.md"] == {"status": "closed", "owner": "carol", "done": False}


def test_set_and_rename_through_query_take_fields_named_ws_and_targets(make_workspace) -> None:
    ws = make_workspace({"a.md": {"frontmatter": {"ws": 1, "targets": 2}}})
    Query(ws).set(ws=10, targets=20).apply(confirm=False)
    assert _on_disk(ws)["a.md"] == {"ws": 10, "targets": 20}
    Query(ws).rename(ws="w", targets="t").apply(confirm=False)
    assert _on_disk(ws)["a.md"] == {"w": 10, "t": 20}


def test_append_through_query_takes_fields_named_self_ws_and_targets(make_workspace) -> None:
    ws = make_workspace({"a.md": {"frontmatter": {"self": [0], "ws": [1], "targets": [2]}}})
    Query(ws).append(self=9, ws=10, targets=20).apply(confirm=False)
    assert _on_disk(ws)["a.md"] == {"self": [0, 9], "ws": [1, 10], "targets": [2, 20]}


def test_rename_absent_field_leaves_file_unchanged(make_workspace) -> None:
    ws = make_workspace(
        {
            "a.md": {"frontmatter": {"status": "open", "owner": "alice"}},
            "b.md": {"frontmatter": {"status": "open"}},
        }
    )
    before = _texts(ws)

    report = Query(ws).rename(owner="assignee").apply(confirm=False)

    assert report.written == ["a.md"]
    assert report.skipped == ["b.md"]
    assert report.errors == []
    assert _texts(ws)["b.md"] == before["b.md"]


def test_rename_onto_existing_key_is_error_and_file_unchanged(make_workspace) -> None:
    ws = make_workspace(
        {
            "a.md": {"frontmatter": {"owner": "alice"}},
            "b.md": {"frontmatter": {"owner": "bob", "assignee": "dave"}},
        }
    )
    before = _texts(ws)

    report = Query(ws).rename(owner="assignee").apply(confirm=False)

    assert report.written == ["a.md"]
    assert report.errors == [("b.md", "rename target already exists: assignee")]
    assert _texts(ws)["b.md"] == before["b.md"]


# ---------- toggle ----------


def test_toggle_through_query_flips_bool_in_each_match(ws) -> None:
    report = Query(ws).where(status="open").toggle("done").apply(confirm=False)

    assert report.written == ["a.md", "b.md"]
    disk = _on_disk(ws)
    assert disk["a.md"]["done"] is True
    assert disk["b.md"]["done"] is False
    assert disk["c.md"]["done"] is False


@pytest.mark.parametrize(
    "frontmatter, error",
    [
        ({"status": "open"}, "cannot toggle absent field: 'done'"),
        ({"done": "yes"}, "cannot toggle non-bool field 'done' (type: str)"),
        ({"done": 1}, "cannot toggle non-bool field 'done' (type: int)"),
        ({"done": None}, "cannot toggle non-bool field 'done' (type: null)"),
    ],
)
def test_toggle_missing_or_non_bool_is_error_and_file_unchanged(
    make_workspace, frontmatter, error
) -> None:
    ws = make_workspace({"a.md": {"frontmatter": {"done": False}}, "b.md": frontmatter})
    before = _texts(ws)

    report = Query(ws).toggle("done").apply(confirm=False)

    assert report.written == ["a.md"]
    assert report.errors == [("b.md", error)]
    assert _texts(ws)["b.md"] == before["b.md"]


# ---------- confirming the edit ----------


def test_apply_without_confirm_fn_asks_once_through_cli_prompt(ws, prompt) -> None:
    Query(ws).where(status="open").toggle("done").apply()

    assert prompt.calls == [((), {})]


def test_apply_yes_writes_files(ws, prompt) -> None:
    prompt.answer = True

    report = Query(ws).where(status="open").toggle("done").apply()

    assert report.aborted is False
    assert report.written == ["a.md", "b.md"]
    assert _on_disk(ws)["a.md"]["done"] is True


def test_apply_no_leaves_files_unchanged_and_aborts(ws, prompt) -> None:
    prompt.answer = False
    before = _texts(ws)

    report = Query(ws).where(status="open").toggle("done").apply()

    assert report.aborted is True
    assert report.written == []
    assert _texts(ws) == before


def test_apply_writes_preview_before_it_asks(ws, prompt) -> None:
    plan = Query(ws).where(status="open").toggle("done")
    expected = plan.preview()
    shown: list[tuple[str, int]] = []

    plan.apply(preview_out=lambda text: shown.append((text, len(prompt.calls))))

    # The preview went out once, while the prompt had not yet been asked.
    assert shown == [(expected, 0)]
    assert len(prompt.calls) == 1


def test_apply_with_no_changes_shows_no_preview_and_does_not_ask(ws, prompt) -> None:
    shown: list[str] = []

    report = Query(ws).rename(missing="other").apply(preview_out=shown.append)

    assert shown == []
    assert prompt.calls == []
    assert report.aborted is False
    assert report.skipped == ["a.md", "b.md", "c.md"]
