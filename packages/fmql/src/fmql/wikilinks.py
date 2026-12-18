"""Wikilink parsing and resolution for Obsidian-shaped vaults.

Three surface shapes:

- Body wikilinks: ``[[Note]]`` and ``[[Note|alias]]`` substrings in a packet body.
- Body embeds: ``![[Note]]`` (Obsidian's transclude-the-content-here syntax) —
  parsed as a sibling edge type (``embeds``) so consumers can distinguish
  "links to" from "transcludes" at query time. The two body parsers are
  mutually exclusive via the negative lookbehind on ``BODY_WIKILINK_RE``.
- Frontmatter values: a scalar that is wholly ``[[X]]`` (possibly inside a list).
  ``![[X]]`` is not parsed in frontmatter — Obsidian doesn't render frontmatter
  values so the embed prefix is meaningless there.

All shapes share the same target syntax (alias after ``|`` ignored for
resolution; ``#heading`` and ``^block-id`` fragments stripped — resolution is
to the file).
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import TYPE_CHECKING, Any, Optional

from fmql.keys import folder_of
from fmql.types import PacketId

if TYPE_CHECKING:
    from fmql.workspace import Workspace

_INNER = r"([^\]|]+)(?:\|[^\]]*)?"
BODY_WIKILINK_RE = re.compile(rf"(?<!!)\[\[{_INNER}\]\]")
BODY_EMBED_RE = re.compile(rf"!\[\[{_INNER}\]\]")
_BODY_LINK_RE = re.compile(rf"(!?)\[\[{_INNER}\]\]")
WHOLE_VALUE_WIKILINK_RE = re.compile(rf"^\s*\[\[{_INNER}\]\]\s*$")

MENTIONS_FIELD = "mentions"
EMBEDS_FIELD = "embeds"


@dataclass(frozen=True)
class WikilinkTarget:
    raw: str
    target: str


@dataclass(frozen=True)
class WikilinkResolution:
    target: Optional[PacketId]
    candidates: tuple[PacketId, ...]


def _normalize_target(raw: str) -> str:
    target = raw.split("#", 1)[0].split("^", 1)[0]
    return target.strip()


def _from_match(raw_inner: str) -> WikilinkTarget:
    return WikilinkTarget(raw=raw_inner, target=_normalize_target(raw_inner))


def _collect_links(regex: re.Pattern[str], body: str) -> list[WikilinkTarget]:
    out: list[WikilinkTarget] = []
    for m in regex.finditer(body):
        link = _from_match(m.group(1))
        if link.target:
            out.append(link)
    return out


def parse_body_wikilinks(body: str) -> list[WikilinkTarget]:
    """Extract every ``[[X]]`` / ``[[X|alias]]`` from a body string.

    Skips ``![[X]]`` embeds via negative lookbehind — those are parsed by
    ``parse_body_embeds`` so an occurrence yields exactly one of ``mentions``
    or ``embeds``, never both. Empty-target matches are dropped.
    """
    return _collect_links(BODY_WIKILINK_RE, body)


def parse_body_embeds(body: str) -> list[WikilinkTarget]:
    """Extract every ``![[X]]`` / ``![[X|alias]]`` from a body string.

    The ``!`` prefix makes these mutually exclusive with ``parse_body_wikilinks``
    (which carries a ``(?<!!)`` lookbehind). Resolution semantics are identical
    to plain wikilinks — alias / ``#heading`` / ``^block`` fragments are stripped
    and the result resolves to the file. Empty-target matches are dropped.
    """
    return _collect_links(BODY_EMBED_RE, body)


def parse_body_links(body: str) -> tuple[list[WikilinkTarget], list[WikilinkTarget]]:
    """Single-pass extraction of body wikilinks and embeds.

    Returns ``(wikilinks, embeds)``. Equivalent to calling ``parse_body_wikilinks``
    and ``parse_body_embeds`` separately, but halves the regex work — used by
    workspace load where both lists are always needed for the same body.
    """
    wikilinks: list[WikilinkTarget] = []
    embeds: list[WikilinkTarget] = []
    for m in _BODY_LINK_RE.finditer(body):
        link = _from_match(m.group(2))
        if not link.target:
            continue
        (embeds if m.group(1) else wikilinks).append(link)
    return wikilinks, embeds


def match_whole_value_wikilink(value: Any) -> Optional[WikilinkTarget]:
    """Return a ``WikilinkTarget`` iff ``value`` is a string wholly wrapped in ``[[]]``."""
    if not isinstance(value, str):
        return None
    m = WHOLE_VALUE_WIKILINK_RE.match(value)
    if m is None:
        return None
    link = _from_match(m.group(1))
    return link if link.target else None


def resolve_wikilink(
    link: WikilinkTarget, workspace: "Workspace", source: Optional[PacketId] = None
) -> WikilinkResolution:
    """Resolve a wikilink to a packet id.

    Path-form (contains ``/``): workspace-relative path lookup; ``.md`` is
    appended if absent. Failing that, the last segment is a key in the folder
    before it (``[[docs/decisions/30]]``), when ``fmql.keys`` keys that folder.

    Basename-form: lookup via ``workspace.index_by_stem()``, with
    alphabetical-by-path tiebreak when more than one packet shares the
    basename. Failing that, the target is a key in the folder of ``source``,
    the packet that holds the link, when ``fmql.keys`` keys that folder.

    Returns a resolution carrying both the chosen target and the full
    candidate list (used by diagnostics).
    """
    target = link.target
    if not target:
        candidates: list[PacketId] = []
    elif "/" in target:
        candidates = _path_candidates(target, workspace)
    else:
        candidates = _name_candidates(target, workspace, source)
    return WikilinkResolution(
        target=candidates[0] if candidates else None, candidates=tuple(candidates)
    )


def _path_candidates(target: str, workspace: "Workspace") -> list[PacketId]:
    path = PurePosixPath(target)
    normalized = path.as_posix()
    candidates = [c for c in (normalized, normalized + ".md") if c in workspace.packets]
    return candidates or workspace.find_by_key(path.parent.as_posix(), path.name)


def _name_candidates(
    target: str, workspace: "Workspace", source: Optional[PacketId]
) -> list[PacketId]:
    stems = sorted(workspace.index_by_stem().get(target, []))
    if stems or source is None:
        return stems
    return workspace.find_by_key(folder_of(source), target)
