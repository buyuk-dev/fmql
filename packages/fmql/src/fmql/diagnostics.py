from __future__ import annotations

from dataclasses import dataclass
from pathlib import PurePosixPath
from typing import Any, Iterable, Literal, Optional

import typer

from fmql.filters import type_name
from fmql.markdown_links import (
    MarkdownLinkTarget,
    match_whole_value_markdown_link,
    normalize_relative_segments,
    resolve_markdown_link,
    resolve_workspace_path,
)
from fmql.resolvers import KeyResolver, name_for
from fmql.types import PacketId, Resolver
from fmql.wikilinks import (
    EMBEDS_FIELD,
    MENTIONS_FIELD,
    match_whole_value_wikilink,
    resolve_wikilink,
)
from fmql.workspace import Workspace

_SUGGESTION_BY_KIND: dict[str, str] = {
    "int": "id",
    "float": "id",
    "str": "uuid",
}


@dataclass(frozen=True)
class FieldMismatch:
    field: str
    populated_packets: int
    total_values: int
    resolved_values: int
    sample_unresolved: tuple[Any, ...]
    resolver_name: str
    suggested_resolver: Optional[str]
    observed_kind: Optional[str] = None
    observed_in_list: bool = False


@dataclass(frozen=True)
class WikilinkDiagnostic:
    """An ambiguous or unresolved wikilink, or an ambiguous ``key``-resolver value (ADR 0024).

    ``raw`` is the link's text, or the key value as written.
    """

    kind: Literal["ambiguous", "unresolved"]
    source: PacketId
    field: str
    raw: Any
    candidates: tuple[PacketId, ...]


MarkdownLinkDiagnosticKind = Literal[
    "ambiguous",
    "unresolved",
    "above_root",
    "missing_leading_slash",
    "outside_workspace",
    "directory_no_index",
]


@dataclass(frozen=True)
class MarkdownLinkDiagnostic:
    """Diagnostic for a body or whole-value frontmatter ``[label](path)`` link.

    The ``kind`` discriminates the failure mode so warnings can answer "why
    doesn't this resolve and what should I do about it" (see ADR 0017).
    ``suggestion`` carries kind-specific structured hints:
    ``missing_leading_slash`` stores the workspace-rooted pid that would
    resolve (no leading slash; the ``/`` lives in the format string);
    ``directory_no_index`` stores the resolved directory path.
    ``tried_indexes`` is populated only for ``directory_no_index`` with the
    ordered list of index filenames the resolver probed, so the warning can
    spell out the exact names the author can rename to / extend the config
    with. Future kinds may add other suggestion shapes.
    """

    kind: MarkdownLinkDiagnosticKind
    source: PacketId
    field: str
    raw: str
    candidates: tuple[PacketId, ...]
    suggestion: Optional[str] = None
    tried_indexes: tuple[str, ...] = ()


# First path segments that look system-absolute on POSIX. Case-sensitive so a
# workspace containing a legitimate top-level `users/` directory isn't
# misclassified — macOS uses `Users`, Linux uses `home`. Both are listed.
_SYSTEM_ABSOLUTE_FIRST_SEGMENTS: frozenset[str] = frozenset(
    {
        "Users",
        "home",
        "tmp",
        "var",
        "private",
        "etc",
        "opt",
        "usr",
        "mnt",
        "media",
        "root",
        "Volumes",
        "System",
        "Library",
        "Applications",
    }
)


def diagnose_field(workspace: Workspace, field: str, resolver: Resolver) -> Optional[FieldMismatch]:
    populated_packets = 0
    total_values = 0
    resolved_values = 0
    unresolved_samples: list[Any] = []
    first_kind: Optional[str] = None
    kinds_uniform = True
    saw_list = False
    for pid, packet in workspace.packets.items():
        raw = packet.as_plain().get(field)
        if raw is None:
            continue
        populated_packets += 1
        if isinstance(raw, (list, tuple)):
            saw_list = True
            items = raw
        else:
            items = [raw]
        for item in items:
            # Wikilink- and markdown-link-shaped items have their own
            # diagnostic channels; they don't contribute to resolver-mismatch
            # counters or they'd double-count as false-positive misses.
            if match_whole_value_wikilink(item) is not None:
                continue
            if match_whole_value_markdown_link(item) is not None:
                continue
            total_values += 1
            if resolver.resolve(item, origin=pid, workspace=workspace) is not None:
                resolved_values += 1
                continue
            if len(unresolved_samples) < 3:
                unresolved_samples.append(item)
            kind = type_name(item)
            if first_kind is None:
                first_kind = kind
            elif kind != first_kind:
                kinds_uniform = False

    if populated_packets == 0 or resolved_values == total_values:
        return None

    suggested = _SUGGESTION_BY_KIND.get(first_kind) if kinds_uniform and first_kind else None
    observed_kind = first_kind if (kinds_uniform and first_kind) else "mixed"
    return FieldMismatch(
        field=field,
        populated_packets=populated_packets,
        total_values=total_values,
        resolved_values=resolved_values,
        sample_unresolved=tuple(unresolved_samples),
        resolver_name=name_for(resolver),
        suggested_resolver=suggested,
        observed_kind=observed_kind,
        observed_in_list=saw_list,
    )


def diagnose_shared_keys(
    workspace: Workspace, field: str, resolver: Resolver
) -> list[WikilinkDiagnostic]:
    """Collect the values of ``field`` whose key two or more packets of one folder share.

    Only a ``key`` resolver has such values: it picks the first packet by path,
    and the diagnostic names the rest. Link-shaped items are skipped, as in
    ``diagnose_field``: their own diagnostics report them.
    """
    if not isinstance(resolver, KeyResolver):
        return []
    out: list[WikilinkDiagnostic] = []
    for src in sorted(workspace.packets):
        raw = workspace.packets[src].as_plain().get(field)
        if raw is None:
            continue
        items = raw if isinstance(raw, (list, tuple)) else [raw]
        for item in items:
            if match_whole_value_wikilink(item) is not None:
                continue
            if match_whole_value_markdown_link(item) is not None:
                continue
            hits = resolver.candidates(item, origin=src, workspace=workspace)
            if len(hits) > 1:
                out.append(WikilinkDiagnostic("ambiguous", src, field, item, tuple(hits)))
    return out


def diagnose_wikilinks(workspace: Workspace, fields: Iterable[str]) -> list[WikilinkDiagnostic]:
    """Collect ambiguous and unresolved wikilink diagnostics for the given fields.

    For ``field == "mentions"``: scans body wikilinks on every packet.
    For ``field == "embeds"``: scans body embeds on every packet.
    For any field: scans frontmatter items wholly wrapped in ``[[]]``.
    """
    seen_fields: set[str] = set()
    out: list[WikilinkDiagnostic] = []

    def _record(src: PacketId, field: str, link) -> None:
        res = resolve_wikilink(link, workspace, src)
        if not res.candidates:
            out.append(WikilinkDiagnostic("unresolved", src, field, link.raw, ()))
        elif len(res.candidates) > 1:
            out.append(WikilinkDiagnostic("ambiguous", src, field, link.raw, res.candidates))

    for field in fields:
        if field in seen_fields:
            continue
        seen_fields.add(field)
        for src in sorted(workspace.packets):
            packet = workspace.packets[src]
            if field == MENTIONS_FIELD:
                for link in workspace.body_wikilinks(src):
                    _record(src, field, link)
            elif field == EMBEDS_FIELD:
                for link in workspace.body_embeds(src):
                    _record(src, field, link)
            raw = packet.as_plain().get(field)
            if raw is None:
                continue
            items = raw if isinstance(raw, (list, tuple)) else [raw]
            for item in items:
                link = match_whole_value_wikilink(item)
                if link is not None:
                    _record(src, field, link)
    return out


def format_warning(mismatch: FieldMismatch) -> str:
    unresolved = mismatch.total_values - mismatch.resolved_values
    sample = ", ".join(repr(v) for v in mismatch.sample_unresolved)
    lines = [
        (
            f"warning: field {mismatch.field!r} has {unresolved} unresolved "
            f"value(s) across {mismatch.populated_packets} packet(s)"
        ),
    ]
    if mismatch.observed_kind is not None:
        shape = (
            f"list[{mismatch.observed_kind}]"
            if mismatch.observed_in_list
            else mismatch.observed_kind
        )
        lines.append(f"  observed as {shape} in {mismatch.populated_packets} packet(s)")
    lines.append(f"  sample: {sample}")
    lines.append(f"  bound resolver: {mismatch.resolver_name}")
    if mismatch.suggested_resolver and mismatch.suggested_resolver != mismatch.resolver_name:
        lines.append("  fix: add to WORKSPACE.md frontmatter:")
        lines.append("    fmql:")
        lines.append("      resolvers:")
        lines.append(f"        {mismatch.field}: {mismatch.suggested_resolver}")
    return "\n".join(lines)


def _would_resolve_workspace_rooted(target: str, workspace: Workspace) -> Optional[str]:
    """Return the workspace-rooted pid the raw target *would* resolve to, or ``None``.

    Used by the ``missing_leading_slash`` classifier: a source-relative miss
    becomes that kind when the same raw target, treated as workspace-rooted,
    matches a packet. Skipped for targets that already start with ``/``
    (a different miss kind) and for trailing-slash directory targets
    (the future ``directory_no_index`` kind).
    """
    if target.startswith("/") or target.endswith("/") or not target:
        return None
    resolved = normalize_relative_segments(target.split("/"))
    if resolved is None or not resolved:
        return None
    return resolved if resolved in workspace.packets else None


def _looks_outside_workspace(target: str, workspace: Workspace) -> bool:
    """Heuristic: does the target look like a system-absolute path outside the workspace?

    Strips an optional leading ``/`` and checks if the first segment is a
    well-known POSIX top-level (``Users``, ``home``, ``tmp``, …). Shadow
    exception: if any workspace packet's first segment matches, the segment
    is a legitimate workspace top-level and we fall through.
    """
    candidate = target.lstrip("/")
    if not candidate:
        return False
    first = candidate.split("/", 1)[0]
    if first not in _SYSTEM_ABSOLUTE_FIRST_SEGMENTS:
        return False
    return not any(pid.split("/", 1)[0] == first for pid in workspace.packets)


def _classify_markdown_link_miss(
    link: MarkdownLinkTarget,
    workspace: Workspace,
    source_pid: PacketId,
) -> tuple[MarkdownLinkDiagnosticKind, Optional[str], tuple[str, ...]]:
    """Classify an unresolved markdown link by failure mode (ADR 0017).

    Order: ``above_root`` → ``directory_no_index`` → ``missing_leading_slash``
    → ``outside_workspace`` → ``unresolved``. Each subsequent kind is the
    fallback when the prior one's signal doesn't fire. Returns
    ``(kind, suggestion, tried_indexes)`` — ``tried_indexes`` is non-empty
    only for ``directory_no_index``.
    """
    target = link.target
    # above_root: source-relative `..` walk popped past workspace top. Applies
    # to both file (`[r](../../foo.md)`) and directory (`[r](../../gtm/)`)
    # targets. Leading-`/` targets can't walk above root.
    rel = target[:-1] if target.endswith("/") else target
    if rel and not rel.startswith("/"):
        combined = PurePosixPath(source_pid).parent / rel
        if normalize_relative_segments(combined.parts) is None:
            return "above_root", None, ()

    # directory_no_index: trailing-slash target survived the above_root check,
    # so the directory path resolves; the index probe in resolve_markdown_link
    # is what failed. Surface the resolved directory and the names tried.
    if target.endswith("/"):
        resolved_dir = resolve_workspace_path(target[:-1], source_pid)
        if resolved_dir is not None:
            return (
                "directory_no_index",
                resolved_dir,
                tuple(workspace.directory_link_indexes),
            )

    # missing_leading_slash: workspace-rooted lookup of raw target succeeds.
    rooted = _would_resolve_workspace_rooted(target, workspace)
    if rooted is not None:
        return "missing_leading_slash", rooted, ()

    # outside_workspace: first segment looks system-absolute and no workspace
    # packet shadows it. Check both leading-/ and raw `Users/...`-shaped
    # inputs — the latter survives source-relative-resolution as a miss when
    # the source dir doesn't contain the segment.
    if _looks_outside_workspace(target, workspace):
        return "outside_workspace", None, ()

    return "unresolved", None, ()


def diagnose_markdown_links(
    workspace: Workspace, fields: Iterable[str]
) -> list[MarkdownLinkDiagnostic]:
    """Collect ambiguous and unresolved markdown-inline-link diagnostics across the given fields."""
    seen_fields: set[str] = set()
    out: list[MarkdownLinkDiagnostic] = []

    def _record(src: PacketId, field: str, link) -> None:
        res = resolve_markdown_link(link, workspace, src)
        if not res.candidates:
            kind, suggestion, tried = _classify_markdown_link_miss(link, workspace, src)
            out.append(MarkdownLinkDiagnostic(kind, src, field, link.raw, (), suggestion, tried))
        elif len(res.candidates) > 1:
            out.append(MarkdownLinkDiagnostic("ambiguous", src, field, link.raw, res.candidates))

    for field in fields:
        if field in seen_fields:
            continue
        seen_fields.add(field)
        for src in sorted(workspace.packets):
            packet = workspace.packets[src]
            if field == MENTIONS_FIELD:
                for link in workspace.body_markdown_links(src):
                    _record(src, field, link)
            raw = packet.as_plain().get(field)
            if raw is None:
                continue
            items = raw if isinstance(raw, (list, tuple)) else [raw]
            for item in items:
                link = match_whole_value_markdown_link(item)
                if link is not None:
                    _record(src, field, link)
    return out


def _picked(candidates: tuple[PacketId, ...]) -> str:
    """The tail of an ambiguous warning: the packet picked, then the rest."""
    chosen, *alternates = candidates
    return f"picked {chosen} (alternates: {', '.join(alternates)})"


def format_wikilink_warning(d: WikilinkDiagnostic) -> str:
    label, occurrence = (
        ("embed", f"![[{d.raw}]]") if d.field == EMBEDS_FIELD else ("wikilink", f"[[{d.raw}]]")
    )
    prefix = f"warning: {label} {occurrence} in {d.source} (field {d.field!r})"
    if d.kind == "unresolved":
        return f"{prefix} matches no packet"
    return f"{prefix} is ambiguous; {_picked(d.candidates)}"


def format_key_warning(d: WikilinkDiagnostic) -> str:
    """The warning for a ``key``-resolver value that names more than one packet."""
    return (
        f"warning: key {d.raw!r} in {d.source} (field {d.field!r}) "
        f"is ambiguous; {_picked(d.candidates)}"
    )


def format_markdown_link_warning(d: MarkdownLinkDiagnostic) -> str:
    occurrence = f"[...]({d.raw})"
    prefix = f"warning: link {occurrence} in {d.source} (field {d.field!r})"
    if d.kind == "unresolved":
        return f"{prefix} matches no packet"
    if d.kind == "above_root":
        return f"{prefix} walks above workspace root — target is outside the indexed corpus"
    if d.kind == "outside_workspace":
        return (
            f"{prefix} points outside workspace — "
            "absolute paths to external locations don't resolve"
        )
    if d.kind == "missing_leading_slash":
        return (
            f"{prefix} matches no packet — did you mean [...](/{d.suggestion})? "
            "(leading slash anchors at workspace root)"
        )
    if d.kind == "directory_no_index":
        dir_str = d.suggestion if d.suggestion else "(workspace root)"
        tried_str = ", ".join(d.tried_indexes) if d.tried_indexes else "(none configured)"
        return (
            f"{prefix} resolves to directory {dir_str!r} but no index file found "
            f"(tried: {tried_str})"
        )
    return f"{prefix} is ambiguous; {_picked(d.candidates)}"


def emit_resolver_warnings(
    workspace: Workspace,
    fields: Iterable[str],
    resolver: Optional[Resolver] = None,
) -> None:
    field_list = list(fields)
    seen: set[str] = set()
    for field in field_list:
        if field in seen:
            continue
        seen.add(field)
        eff_resolver = resolver or workspace.resolvers.get(field) or workspace.default_resolver
        mismatch = diagnose_field(workspace, field, eff_resolver)
        if mismatch is not None:
            typer.echo(format_warning(mismatch), err=True)
        for key_diagnostic in diagnose_shared_keys(workspace, field, eff_resolver):
            typer.echo(format_key_warning(key_diagnostic), err=True)
    for diagnostic in diagnose_wikilinks(workspace, field_list):
        typer.echo(format_wikilink_warning(diagnostic), err=True)
    for md_diagnostic in diagnose_markdown_links(workspace, field_list):
        typer.echo(format_markdown_link_warning(md_diagnostic), err=True)


def maybe_emit_warnings(
    workspace: Workspace,
    fields: Iterable[str],
    *,
    diagnose: bool,
    resolver: Optional[Resolver] = None,
) -> None:
    """Emit resolver / wikilink / markdown-link warnings if CLI or workspace opts in."""
    if diagnose or workspace.diagnose_default:
        emit_resolver_warnings(workspace, fields, resolver=resolver)
