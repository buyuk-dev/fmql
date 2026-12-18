"""Shared forward + reverse edge enumeration.

Single source of truth used by ``traversal``, ``subgraph``, and
``cypher/executor``. Honors four edge sources:

- Body wikilinks (``[[Note]]`` / ``[[Note|alias]]``) for the special field
  name ``"mentions"``.
- Body markdown inline links (``[label](Note.md)``) — also for ``"mentions"``.
  Unioned with body wikilinks under the same field (ADR 0014: same semantic
  intent, two syntaxes). Per-call dedup handles cross-syntax duplicates.
- Body embeds (``![[Note]]``) for the special field name ``"embeds"``. The
  three body parsers are mutually exclusive — an occurrence yields exactly
  one of the three edge types, never two or three.
- Frontmatter values: items whose whole-value matches ``[[X]]`` resolve as
  wikilinks, items whose whole-value matches ``[label](path)`` resolve as
  markdown inline links, all other items go through the configured resolver.
  The three paths are mutually exclusive per item — whichever matches first
  wins and the resolver is not called for that item.

Targets are deduped per call so a body + frontmatter overlap (or a duplicate
across the two body syntaxes) yields a single edge.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Iterator, Optional

from fmql.markdown_links import match_whole_value_markdown_link, resolve_markdown_link
from fmql.types import PacketId, Resolver
from fmql.wikilinks import (
    EMBEDS_FIELD,
    MENTIONS_FIELD,
    match_whole_value_wikilink,
    resolve_wikilink,
)

if TYPE_CHECKING:
    from fmql.workspace import Workspace


def _iter_raw(raw: Any) -> Iterator[Any]:
    if raw is None:
        return
    if isinstance(raw, (list, tuple)):
        yield from raw
    else:
        yield raw


def iter_body_wikilink_targets(workspace: "Workspace", pid: PacketId) -> Iterator[PacketId]:
    """Resolved body-wikilink targets for a packet, dropping danglers."""
    for link in workspace.body_wikilinks(pid):
        tgt = resolve_wikilink(link, workspace, pid).target
        if tgt is not None:
            yield tgt


def iter_body_embed_targets(workspace: "Workspace", pid: PacketId) -> Iterator[PacketId]:
    """Resolved body-embed targets for a packet, dropping danglers."""
    for link in workspace.body_embeds(pid):
        tgt = resolve_wikilink(link, workspace, pid).target
        if tgt is not None:
            yield tgt


def iter_body_markdown_link_targets(workspace: "Workspace", pid: PacketId) -> Iterator[PacketId]:
    """Resolved body markdown-inline-link targets for a packet, dropping danglers."""
    for link in workspace.body_markdown_links(pid):
        tgt = resolve_markdown_link(link, workspace, pid).target
        if tgt is not None:
            yield tgt


# Maps a field name to the body-link iterators whose outputs contribute to it.
# Mentions fuses two body syntaxes (wikilinks + markdown links) per ADR 0014;
# embeds is its own field per ADR 0013. Per-field registration replaces the
# parallel if/elif branches that would otherwise live in iter_forward_targets
# and Workspace.reverse_index.
_BODY_TARGET_ITERATORS_BY_FIELD: dict[str, tuple] = {
    MENTIONS_FIELD: (iter_body_wikilink_targets, iter_body_markdown_link_targets),
    EMBEDS_FIELD: (iter_body_embed_targets,),
}


def iter_body_targets_for_field(
    workspace: "Workspace", pid: PacketId, field: str
) -> Iterator[PacketId]:
    """Yield body-derived targets across every source syntax registered for ``field``."""
    for iter_fn in _BODY_TARGET_ITERATORS_BY_FIELD.get(field, ()):
        yield from iter_fn(workspace, pid)


def resolve_item(
    workspace: "Workspace",
    src: PacketId,
    item: Any,
    resolver: Resolver,
) -> Optional[PacketId]:
    """Resolve a single frontmatter item to a target pid.

    Wikilink-shaped items (whole value wrapped in ``[[]]``) win first;
    markdown-link-shaped items (whole value ``[label](path)``) win second;
    everything else falls through to the configured resolver. The two
    whole-value forms are mutually exclusive per item, so the resolver is not
    called for either.
    """
    link = match_whole_value_wikilink(item)
    if link is not None:
        return resolve_wikilink(link, workspace, src).target
    md_link = match_whole_value_markdown_link(item)
    if md_link is not None:
        return resolve_markdown_link(md_link, workspace, src).target
    return resolver.resolve(item, origin=src, workspace=workspace)


def iter_forward_targets(
    workspace: "Workspace",
    pid: PacketId,
    field: str,
    resolver: Resolver,
) -> Iterator[PacketId]:
    packet = workspace.packets.get(pid)
    if packet is None:
        return

    seen: set[PacketId] = set()

    for tgt in iter_body_targets_for_field(workspace, pid, field):
        if tgt not in seen:
            seen.add(tgt)
            yield tgt

    raw = packet.as_plain().get(field)
    for item in _iter_raw(raw):
        tgt = resolve_item(workspace, pid, item, resolver)
        if tgt is not None and tgt not in seen:
            seen.add(tgt)
            yield tgt


def iter_reverse_sources(
    workspace: "Workspace",
    pid: PacketId,
    field: str,
    resolver: Resolver,
) -> Iterator[PacketId]:
    yield from workspace.reverse_index(field, resolver).get(pid, ())
