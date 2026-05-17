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

Resolution is path-form by syntax: ``[label](path)`` *is* path-shaped. Per
ADR 0015 the path is **source-relative** by default (CommonMark / GitHub /
mkdocs / Obsidian convention): the target is joined with the source packet's
parent directory and normalized (``.`` dropped, ``..`` pops a segment).
A leading ``/`` switches to workspace-root anchoring — ``[x](/foo.md)``
resolves to ``foo.md`` from the workspace root. ``.md`` is appended only when
the target's last segment has no extension (``[x](Note)`` → ``Note.md``;
``[x](photo.png)`` is left alone — non-markdown attachments dangle rather
than getting mangled into ``photo.png.md``). Percent-escapes are decoded
via :func:`urllib.parse.unquote` (Obsidian doesn't percent-encode
wikilinks; this is markdown-link-specific).

First-iteration scope per task 0032: balanced ``[...]`` / ``(...)``, no nested
brackets, no angle-bracketed URLs, no reference-style links. Extend in a
follow-up if real vaults trip on it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import TYPE_CHECKING, Any, Iterable, Optional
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
    # ``.md`` is appended only when the target's last segment has no
    # extension — ``Note`` → ``Note.md`` (markdown shorthand) but
    # ``photo.png`` / ``script.py`` are left alone so they resolve as
    # dangling instead of getting mangled into ``photo.png.md``.
    stripped = raw.strip()
    if not stripped:
        return ""
    if "://" in stripped:
        return ""
    path = stripped.split("#", 1)[0].split("?", 1)[0]
    if not path:
        return ""
    decoded = unquote(path)
    last_segment = decoded.rsplit("/", 1)[-1]
    if "." not in last_segment:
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


def _normalize_relative_segments(parts: Iterable[str]) -> Optional[str]:
    """Collapse ``.`` and ``..`` segments POSIX-style. ``None`` if walking above root."""
    out: list[str] = []
    for part in parts:
        if part in ("", "."):
            continue
        if part == "..":
            if not out:
                return None
            out.pop()
            continue
        out.append(part)
    return "/".join(out)


def resolve_markdown_link(
    link: MarkdownLinkTarget,
    workspace: "Workspace",
    source_pid: PacketId,
) -> MarkdownLinkResolution:
    """Resolve a markdown inline link to a packet id (ADR 0015).

    - Leading ``/``: strip, look up workspace-rooted (``[x](/foo.md)`` →
      ``foo.md``).
    - Otherwise: source-relative. The target is joined with the parent
      directory of ``source_pid`` and segment-normalized (``.`` dropped,
      ``..`` pops one segment). A walk that pops past the workspace root
      returns no candidates.

    Returns a :class:`MarkdownLinkResolution` with at most one candidate —
    markdown links are unambiguous by syntax (path-form), so there is no
    basename fallback or alphabetical tiebreak.
    """
    target = link.target
    if not target:
        return MarkdownLinkResolution(target=None, candidates=())

    if target.startswith("/"):
        resolved = target.lstrip("/")
    else:
        combined = PurePosixPath(source_pid).parent / target
        normalized = _normalize_relative_segments(combined.parts)
        if normalized is None:
            return MarkdownLinkResolution(target=None, candidates=())
        resolved = normalized

    if resolved in workspace.packets:
        return MarkdownLinkResolution(target=resolved, candidates=(resolved,))
    return MarkdownLinkResolution(target=None, candidates=())
