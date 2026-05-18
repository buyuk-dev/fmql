"""stdlib-`sqlite3`-shaped surface over apsw, narrowed to what fmql-semantic uses.

apsw runs each statement in its own implicit transaction unless an explicit one
is open, which would turn a tight `INSERT` loop into one fsync per row under
WAL. stdlib `sqlite3` instead lazily issues `BEGIN` before the first DML and
waits for `commit()`. The shim mirrors that: auto-BEGIN on the first
INSERT/UPDATE/DELETE/REPLACE when not already in a transaction, `commit()`
ends it. PRAGMAs and DDL fall through unchanged so `PRAGMA journal_mode=WAL`
(silently ignored inside a transaction) works.
"""

from __future__ import annotations

from typing import Any, Iterable, Iterator, Sequence

import apsw

Error = apsw.Error
OperationalError = apsw.SQLError


_DML_KEYWORDS = frozenset(("insert", "update", "delete", "replace"))


def _is_dml(sql: str) -> bool:
    stripped = sql.lstrip()
    if not stripped:
        return False
    return stripped.split(None, 1)[0].lower() in _DML_KEYWORDS


def connect(path: str, *, readonly: bool = False) -> "Connection":
    if readonly:
        flags = apsw.SQLITE_OPEN_READONLY
    else:
        flags = apsw.SQLITE_OPEN_READWRITE | apsw.SQLITE_OPEN_CREATE
    return Connection(apsw.Connection(path, flags=flags))


class Connection:
    """Wraps `apsw.Connection` with a stdlib-shaped surface."""

    def __init__(self, conn: apsw.Connection) -> None:
        self._conn = conn

    def execute(self, sql: str, params: Sequence[Any] | None = None) -> "Cursor":
        self._maybe_begin(sql)
        cur = self._conn.cursor()
        if params is None:
            cur.execute(sql)
        else:
            cur.execute(sql, params)
        return Cursor(cur)

    def executemany(self, sql: str, params_iter: Iterable[Sequence[Any]]) -> None:
        self._maybe_begin(sql)
        cur = self._conn.cursor()
        cur.executemany(sql, params_iter)

    def commit(self) -> None:
        if self._conn.in_transaction:
            self._conn.cursor().execute("COMMIT")

    def close(self) -> None:
        self.commit()
        self._conn.close()

    def enable_load_extension(self, on: bool) -> None:
        self._conn.enable_load_extension(on)

    def load_extension(self, path: str) -> None:
        self._conn.load_extension(path)

    def _maybe_begin(self, sql: str) -> None:
        if _is_dml(sql) and not self._conn.in_transaction:
            self._conn.cursor().execute("BEGIN")


class Cursor:
    """Wraps `apsw.Cursor` with `fetchone` / `fetchall` / iteration."""

    def __init__(self, cur: apsw.Cursor) -> None:
        self._cur = cur

    def fetchone(self) -> tuple | None:
        return next(iter(self._cur), None)

    def fetchall(self) -> list[tuple]:
        return list(self._cur)

    def __iter__(self) -> Iterator[tuple]:
        return iter(self._cur)
