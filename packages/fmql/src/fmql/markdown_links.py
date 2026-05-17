"""CommonMark inline-link parsing and resolution for `[label](path.md)` syntax.

Two surface shapes (parallel to the wikilinks/embeds split, but fused at the
edge layer — see ADR 0014):

- Body inline links: ``[label](Note.md)`` substrings in a packet body. Image
  syntax ``![label](image.png)`` is excluded via negative lookbehind on the
  body regex. Each surviving occurrence becomes a ``mentions`` edge, unioned
  with body wikilinks under the same field name.
- Frontmatter whole-value: a scalar that is wholly ``[label](path)``
  (optionally surrounded by whitespace). Creates an edge typed by the
  property name, symmetric with the ``[[X]]`` whole-value rule.

Parse-time filters (no edge emitted, no diagnostic noise):

- External URLs: target contains ``://`` (any scheme).
- Anchor-only: target reduces to empty after stripping ``#…`` / ``?…``.
- Empty: target is empty after whitespace trim.

Resolution is path-form by syntax: ``[label](path)`` *is* path-shaped.
Workspace-relative POSIX lookup, ``.md`` appended if absent, percent-escapes
decoded via :func:`urllib.parse.unquote` (Obsidian doesn't percent-encode
wikilinks; this is markdown-link-specific).

First-iteration scope per task 0032: balanced ``[...]`` / ``(...)``, no nested
brackets, no angle-bracketed URLs, no reference-style links. Extend in a
follow-up if real vaults trip on it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional
from urllib.parse import unquote

from fmql.types import PacketId

if TYPE_CHECKING:
    from fmql.workspace import Workspace

_INNER = r"\[([^\[\]]*)\]\(([^)]*)\)"
BODY_INLINE_LINK_RE = re.compile(rf"(?<!!){_INNER}")
WHOLE_VALUE_INLINE_LINK_RE = re.compile(rf"^\s*{_INNER}\s*$")


@dataclass(frozen=True)
class MarkdownLinkTarget:
    raw: str
    target: str


@dataclass(frozen=True)
class MarkdownLinkResolution:
    target: Optional[PacketId]
    candidates: tuple[PacketId, ...]


def _normalize_target(raw: str) -> str:
    # Order: external check before fragment strip (so http://x#y is external);
    # fragment strip before unquote (so %23 doesn't get mistaken for #).
    stripped = raw.strip()
    if not stripped:
        return ""
    if "://" in stripped:
        return ""
    path = stripped.split("#", 1)[0].split("?", 1)[0]
    if not path:
        return ""
    decoded = unquote(path)
    if not decoded.endswith(".md"):
        decoded = decoded + ".md"
    return decoded


def _from_match(raw_url: str) -> Optional[MarkdownLinkTarget]:
    target = _normalize_target(raw_url)
    if not target:
        return None
    return MarkdownLinkTarget(raw=raw_url, target=target)


def parse_body_markdown_links(body: str) -> list[MarkdownLinkTarget]:
    """Extract every ``[label](url)`` from a body, excluding images and external URLs."""
    out: list[MarkdownLinkTarget] = []
    for m in BODY_INLINE_LINK_RE.finditer(body):
        link = _from_match(m.group(2))
        if link is not None:
            out.append(link)
    return out


def match_whole_value_markdown_link(value: Any) -> Optional[MarkdownLinkTarget]:
    """Return a ``MarkdownLinkTarget`` iff ``value`` is a string wholly ``[label](path)``."""
    if not isinstance(value, str):
        return None
    m = WHOLE_VALUE_INLINE_LINK_RE.match(value)
    if m is None:
        return None
    return _from_match(m.group(2))


def resolve_markdown_link(
    link: MarkdownLinkTarget, workspace: "Workspace"
) -> MarkdownLinkResolution:
    """Resolve a markdown inline link to a packet id via direct path lookup."""
    target = link.target
    if not target:
        return MarkdownLinkResolution(target=None, candidates=())
    if target in workspace.packets:
        return MarkdownLinkResolution(target=target, candidates=(target,))
    return MarkdownLinkResolution(target=None, candidates=())
