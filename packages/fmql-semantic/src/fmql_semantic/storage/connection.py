from __future__ import annotations

from pathlib import Path

from fmql.search.errors import BackendUnavailableError
from fmql_semantic import _sqlite
from fmql_semantic.errors import IndexNotFoundError


def open_db(
    path: str | Path, *, readonly: bool = False, load_vec: bool = True
) -> _sqlite.Connection:
    p = Path(path)
    if readonly:
        if not p.exists():
            raise IndexNotFoundError(f"index not found: {p}")
        conn = _sqlite.connect(str(p), readonly=True)
    else:
        p.parent.mkdir(parents=True, exist_ok=True)
        conn = _sqlite.connect(str(p))
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")

    if load_vec:
        try:
            _load_sqlite_vec(conn)
        except ImportError as e:
            conn.close()
            raise BackendUnavailableError(
                "sqlite-vec is not installed. Install it with `pip install sqlite-vec`."
            ) from e
    return conn


def probe_extension_support() -> bool:
    """True iff sqlite-vec is importable and loadable."""
    try:
        conn = _sqlite.connect(":memory:")
    except _sqlite.Error:
        return False
    try:
        try:
            _load_sqlite_vec(conn)
        except (ImportError, _sqlite.Error):
            return False
        return True
    finally:
        conn.close()


def _load_sqlite_vec(conn: _sqlite.Connection) -> None:
    import sqlite_vec  # type: ignore

    conn.enable_load_extension(True)
    try:
        sqlite_vec.load(conn)
    finally:
        conn.enable_load_extension(False)
