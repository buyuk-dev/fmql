from __future__ import annotations

from pathlib import Path


def test_enable_load_extension_loads_sqlite_vec(tmp_path: Path) -> None:
    # Pre-apsw, this raised on macOS system Python and stripped-down Linux
    # distro builds. Test pins we don't regress (see ADR 0020, task 0009).
    import sqlite_vec  # type: ignore

    from fmql_semantic._sqlite import connect

    conn = connect(str(tmp_path / "smoke.db"))
    try:
        conn.enable_load_extension(True)
        sqlite_vec.load(conn)
        row = conn.execute("SELECT vec_version()").fetchone()
        assert row is not None
        assert isinstance(row[0], str) and row[0]
    finally:
        conn.close()
