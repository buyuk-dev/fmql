from __future__ import annotations

import sys
from pathlib import Path

import pytest

from fmql.search.errors import BackendUnavailableError
from fmql_semantic import SemanticBackend, _sqlite
from fmql_semantic.storage import connection
from fmql_semantic.storage.connection import open_db

pytestmark = pytest.mark.usefixtures("embed_model_env")

NOTES = {f"p{i}.md": (f"P{i}", f"word{i} common") for i in range(3)}


@pytest.fixture
def build(write_notes, tmp_location):
    """Builds an index of NOTES at tmp_location; returns the backend."""

    def build() -> SemanticBackend:
        backend = SemanticBackend()
        backend.build(write_notes(NOTES), tmp_location)
        return backend

    return build


def _pragma(location: str, name: str):
    conn = _sqlite.connect(location, readonly=True)
    try:
        return conn.execute(f"PRAGMA {name}").fetchone()[0]
    finally:
        conn.close()


# ----------------------------------------------------------------------- database setup


def test_built_index_is_in_wal_mode(build, tmp_location):
    build()

    assert _pragma(tmp_location, "journal_mode") == "wal"


def test_writable_connection_syncs_normal(tmp_path):
    conn = open_db(tmp_path / "idx.db", load_vec=False)
    try:
        assert conn.execute("PRAGMA synchronous").fetchone()[0] == 1  # NORMAL
    finally:
        conn.close()


def test_sparse_only_query_needs_no_sqlite_vec_but_hybrid_does(build, tmp_location, monkeypatch):
    backend = build()

    def fail_to_load(conn):
        raise ImportError("no sqlite-vec")

    monkeypatch.setattr(connection, "_load_sqlite_vec", fail_to_load)

    hits = backend.query("common", tmp_location, options={"sparse_only": True})
    assert {h.packet_id for h in hits} == {"p0.md", "p1.md", "p2.md"}
    with pytest.raises(BackendUnavailableError, match="sqlite-vec"):
        backend.query("common", tmp_location)


# ------------------------------------------------------------------------- progress bar


class _Terminal:
    def __init__(self, tty: bool) -> None:
        self.tty = tty

    def isatty(self) -> bool:
        return self.tty

    def write(self, text: str) -> int:
        return len(text)

    def flush(self) -> None:
        pass


class _FakeTqdm:
    bars: list["_FakeTqdm"] = []

    def __init__(self, **kwargs) -> None:
        self.kwargs = kwargs
        self.counted = 0
        self.closed = False
        _FakeTqdm.bars.append(self)

    def update(self, n: int = 1) -> None:
        self.counted += n

    def close(self) -> None:
        self.closed = True


@pytest.fixture
def tqdm_bars(monkeypatch) -> list[_FakeTqdm]:
    _FakeTqdm.bars = []

    class _Module:
        tqdm = _FakeTqdm

    monkeypatch.setitem(sys.modules, "tqdm", _Module)
    return _FakeTqdm.bars


def test_no_bar_without_a_terminal(build, monkeypatch, tqdm_bars):
    monkeypatch.setattr(sys, "stderr", _Terminal(tty=False))

    build()

    assert tqdm_bars == []


def test_no_bar_when_nothing_is_to_be_embedded(build, monkeypatch, tqdm_bars):
    monkeypatch.setattr(sys, "stderr", _Terminal(tty=True))
    build()
    tqdm_bars.clear()

    build()  # same packets: everything is skipped

    assert tqdm_bars == []


def test_bar_with_a_terminal_is_named_for_its_task_and_counts_documents(
    build, monkeypatch, tqdm_bars
):
    monkeypatch.setattr(sys, "stderr", _Terminal(tty=True))

    build()

    [bar] = tqdm_bars
    assert bar.kwargs["desc"] == "embedding"
    assert bar.kwargs["total"] == 3
    assert bar.kwargs["unit"] == "pkt"
    assert bar.counted == 3
    assert bar.closed


def test_no_bar_and_no_failure_when_tqdm_is_missing(build, tmp_location, monkeypatch):
    monkeypatch.setattr(sys, "stderr", _Terminal(tty=True))
    monkeypatch.setitem(sys.modules, "tqdm", None)  # `import tqdm` raises ImportError

    build()

    assert Path(tmp_location).exists()
