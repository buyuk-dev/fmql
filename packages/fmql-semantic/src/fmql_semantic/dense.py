from __future__ import annotations

from typing import Sequence

from sqlite_vec import serialize_float32  # type: ignore

from fmql_semantic import _sqlite

# sqlite-vec rejects a knn query whose k is above this.
MAX_KNN_K = 4096


def dense_search(
    conn: _sqlite.Connection,
    query_vec: Sequence[float],
    *,
    fetch_k: int,
) -> list[tuple[str, float]]:
    """Return [(packet_id, score)] ordered by descending similarity. Score = -distance.

    `fetch_k` is clamped to what sqlite-vec accepts.
    """
    rows = conn.execute(
        "SELECT v.rowid, v.distance, p.packet_id "
        "FROM vectors v JOIN packets p ON p.id = v.rowid "
        "WHERE v.embedding MATCH ? AND k = ? "
        "ORDER BY v.distance",
        (serialize_float32(list(query_vec)), min(fetch_k, MAX_KNN_K)),
    ).fetchall()
    return [(packet_id, -float(distance)) for _, distance, packet_id in rows]
