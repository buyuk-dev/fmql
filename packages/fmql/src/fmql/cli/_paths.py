from __future__ import annotations

import sys
from pathlib import Path
from typing import IO, Optional

from fmql.errors import FmqlError
from fmql.types import PacketId

STDIN_PATHS_MARKER = "-"


def normalize_to_workspace(
    raw: str,
    *,
    workspace_root: Path,
    cwd: Optional[Path] = None,
) -> PacketId:
    """Return a workspace-relative POSIX string for ``raw``.

    Rules:
      - Absolute path inside ``workspace_root`` → POSIX path relative to root.
      - Absolute path outside ``workspace_root`` → :class:`FmqlError`.
      - Relative path → resolved against ``cwd`` (default :func:`Path.cwd`)
        then normalized to workspace-relative.

    The returned string is always POSIX, never absolute, never ``./``-prefixed,
    matching the format used by :class:`fmql.workspace.Workspace` packet ids.

    Both ``raw`` and ``workspace_root`` are resolved (symlinks followed) so a
    symlinked-into-workspace absolute path normalizes correctly.
    """
    return _normalize(raw, ws_root=workspace_root.resolve(), cwd=cwd)


def _normalize(raw: str, *, ws_root: Path, cwd: Optional[Path]) -> PacketId:
    """Internal: same contract as :func:`normalize_to_workspace` but expects
    ``ws_root`` to already be resolved. Lets loop callers resolve once."""
    if not raw:
        raise FmqlError("empty path")
    candidate = Path(raw).expanduser()
    if not candidate.is_absolute():
        base = cwd if cwd is not None else Path.cwd()
        candidate = base / candidate
    resolved = candidate.resolve(strict=False)
    try:
        rel = resolved.relative_to(ws_root)
    except ValueError as e:
        raise FmqlError(f"path outside workspace: {raw}") from e
    posix = rel.as_posix()
    if posix in ("", "."):
        raise FmqlError(f"path resolves to workspace root, not a packet: {raw}")
    return posix


def read_packet_ids_from_stdin(
    workspace_root: Path,
    *,
    stream: Optional[IO[str]] = None,
    cwd: Optional[Path] = None,
) -> list[PacketId]:
    """Read one path per line from ``stream`` (default :data:`sys.stdin`).

    Blank lines and lines whose first non-whitespace character is ``#`` are
    skipped (so users can pipe annotated path lists). Each remaining line is
    normalized via :func:`normalize_to_workspace`; out-of-workspace paths raise
    :class:`FmqlError`. The returned list is order-preserving and deduplicated.

    Relative paths on stdin default to **workspace-rooted** interpretation
    (``cwd=workspace_root``) so that pipelines like
    ``fmql query … --format paths | fmql query -`` round-trip regardless of
    the cwd at each step — the source command emits workspace-relative paths,
    and the consumer must agree on that frame. Callers that need cwd-rooted
    interpretation can pass an explicit ``cwd``.
    """
    src = stream if stream is not None else sys.stdin
    ws_root = workspace_root.resolve()
    effective_cwd = cwd if cwd is not None else workspace_root
    ids: list[PacketId] = []
    seen: set[PacketId] = set()
    for raw_line in src:
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        pid = _normalize(line, ws_root=ws_root, cwd=effective_cwd)
        if pid in seen:
            continue
        seen.add(pid)
        ids.append(pid)
    return ids
