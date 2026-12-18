from __future__ import annotations

from pathlib import Path

import pytest

from fmql.query import Query
from fmql.search import (
    BackendKindError,
    BackendNotFoundError,
    SearchHit,
    get_backend,
)
from fmql.search.backends.grep import GrepBackend
from fmql.workspace import Workspace


def _make_ws(tmp_path: Path) -> Workspace:
    (tmp_path / "a.md").write_text(
        "---\ntags: [urgent]\nowner: alice\n---\nPlease review the spec.\n",
        encoding="utf-8",
    )
    (tmp_path / "b.md").write_text(
        "---\ntags: [normal]\nowner: bob\n---\nSecond body text.\n",
        encoding="utf-8",
    )
    (tmp_path / "c.md").write_text(
        "---\ntags: [backend]\nowner: charlie\n---\nPrivate notes.\n",
        encoding="utf-8",
    )
    return Workspace(tmp_path)


def test_grep_matches_body(tmp_path: Path):
    ws = _make_ws(tmp_path)
    be = GrepBackend()
    hits = be.query("spec", ws)
    assert [h.packet_id for h in hits] == ["a.md"]
    hits = be.query("Body", ws)
    assert [h.packet_id for h in hits] == ["b.md"]  # case-insensitive by default


def test_grep_matches_frontmatter(tmp_path: Path):
    ws = _make_ws(tmp_path)
    be = GrepBackend()
    assert [h.packet_id for h in be.query("alice", ws)] == ["a.md"]
    assert [h.packet_id for h in be.query("backend", ws)] == ["c.md"]


def test_grep_no_match(tmp_path: Path):
    ws = _make_ws(tmp_path)
    assert GrepBackend().query("zzzzz", ws) == []


def test_grep_empty_query(tmp_path: Path):
    ws = _make_ws(tmp_path)
    assert GrepBackend().query("", ws) == []


def test_grep_hit_is_searchhit(tmp_path: Path):
    ws = _make_ws(tmp_path)
    hits = GrepBackend().query("spec", ws)
    assert all(isinstance(h, SearchHit) for h in hits)
    assert hits[0].score == 1.0
    assert hits[0].snippet is None


def test_registry_resolves_grep():
    be = get_backend("grep")
    assert be.name == "grep"


def test_registry_raises_on_unknown():
    with pytest.raises(BackendNotFoundError):
        get_backend("does-not-exist")


def test_query_search_uses_grep_by_default(tmp_path: Path):
    ws = _make_ws(tmp_path)
    ids = Query(ws).search("alice").ids()
    assert ids == ["a.md"]


def test_query_search_composes_with_where(tmp_path: Path):
    ws = _make_ws(tmp_path)
    assert Query(ws).where(owner="alice").search("spec").ids() == ["a.md"]
    assert Query(ws).where(owner="bob").search("spec").ids() == []


def test_query_search_unknown_backend_raises(tmp_path: Path):
    ws = _make_ws(tmp_path)
    with pytest.raises(BackendNotFoundError):
        Query(ws).search("foo", index="nope").ids()


def test_query_search_indexed_without_location_raises(tmp_path: Path, fake_index):
    ws = _make_ws(tmp_path)

    fake_index.has_default = False
    with pytest.raises(BackendKindError):
        Query(ws).search("x", index="fake-index").ids()


# ---------- how a query uses an indexed search ----------


def _default_asked(record) -> int:
    return [method for method, _ in record.calls].count("default_location")


def test_query_search_indexed_with_default_location(tmp_path: Path, fake_index):
    ws = _make_ws(tmp_path)
    fake_index.hits = [SearchHit(packet_id="a.md", score=0.5)]

    ids = Query(ws).search("x", index="fake-index").ids()

    assert ids == ["a.md"]
    assert [q["location"].endswith(".fake-index") for q in fake_index.queries] == [True]
    assert _default_asked(fake_index) == 1


def test_query_search_passes_given_location(tmp_path: Path, fake_index):
    ws = _make_ws(tmp_path)
    fake_index.hits = [SearchHit(packet_id="b.md", score=0.5)]

    ids = Query(ws).search("x", index="fake-index", location="/elsewhere/index").ids()

    assert ids == ["b.md"]
    assert [q["location"] for q in fake_index.queries] == ["/elsewhere/index"]
    assert _default_asked(fake_index) == 0


def test_query_search_asks_for_one_hit_per_document(tmp_path: Path, fake_index):
    ws = _make_ws(tmp_path)

    Query(ws).search("x", index="fake-index", location="idx").ids()

    assert [q["k"] for q in fake_index.queries] == [3]


def test_query_search_asks_for_one_hit_on_empty_workspace(tmp_path: Path, fake_index):
    ws = Workspace(tmp_path)

    assert Query(ws).search("x", index="fake-index", location="idx").ids() == []
    assert [q["k"] for q in fake_index.queries] == [1]


def test_query_search_returns_hits_in_document_order(tmp_path: Path, fake_index):
    ws = _make_ws(tmp_path)
    fake_index.hits = [
        SearchHit(packet_id="c.md", score=0.9),
        SearchHit(packet_id="a.md", score=0.2),
    ]

    assert Query(ws).search("x", index="fake-index", location="idx").ids() == ["a.md", "c.md"]


def test_query_search_drops_hit_for_unknown_document(tmp_path: Path, fake_index):
    ws = _make_ws(tmp_path)
    fake_index.hits = [
        SearchHit(packet_id="ghost.md", score=0.9),
        SearchHit(packet_id="b.md", score=0.5),
    ]

    assert Query(ws).search("x", index="fake-index", location="idx").ids() == ["b.md"]
