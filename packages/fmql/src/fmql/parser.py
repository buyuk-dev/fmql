from __future__ import annotations

import re
import warnings
from pathlib import Path
from typing import Any, Optional

from ruamel.yaml.comments import CommentedMap
from ruamel.yaml.error import YAMLError

from fmql.errors import ParseError
from fmql.packet import Packet
from fmql.types import PacketId
from fmql.yaml_io import (
    InvalidScalar,
    dump_fast,
    dump_round_trip,
    load_fast,
    load_round_trip,
)

BOM = "\ufeff"
FENCE = "---"


def _detect_eol(text: str) -> str:
    crlf = text.find("\r\n")
    lf = text.find("\n")
    if crlf != -1 and (lf == -1 or crlf <= lf):
        return "\r\n"
    return "\n"


def _load_yaml(text: str, *, fast: bool, strict: bool, invalid: list[str]) -> dict[str, Any]:
    empty: dict[str, Any] = {} if fast else CommentedMap()
    if not text.strip():
        return empty
    load = load_fast if fast else load_round_trip
    try:
        data = load(text, strict=strict, invalid=invalid)
    except InvalidScalar as e:
        raise ParseError(str(e)) from e
    except YAMLError as e:
        raise ParseError(f"invalid YAML frontmatter: {e}") from e
    if data is None:
        return empty
    if not isinstance(data, dict):
        raise ParseError(f"frontmatter must be a YAML mapping, got {type(data).__name__}")
    return data


def warn_read_as_text(source: str, values: list[str]) -> None:
    """Warn about each value shaped like a number or date that is not a valid
    one, read as text from ``source``."""
    for value in values:
        warnings.warn(
            f"{source}: {value!r} is not a valid number or date; read as text", stacklevel=3
        )


def _fence_pattern(eol: str) -> re.Pattern[str]:
    """The frontmatter block: closed by the first fence line after the opening
    one. Its lines are optional and lazy (``??``), so an empty block
    (``---``, ``---``) ends at once and a ``---`` line in the body stays in
    the body."""
    esc_fence = re.escape(FENCE)
    esc_eol = re.escape(eol)
    return re.compile(
        rf"^{esc_fence}{esc_eol}((?:.*?{esc_eol})??){esc_fence}(?:{esc_eol}|\Z)",
        re.DOTALL,
    )


def parse(
    text: str,
    *,
    abspath: Path,
    pid: Optional[PacketId] = None,
    fast: bool = False,
    strict: bool = False,
) -> Packet:
    """Parse a frontmatter+markdown string into a :class:`Packet`.

    Splits a leading YAML frontmatter block (delimited by ``---`` fences) from
    the markdown body. The returned packet preserves enough state to round-trip
    losslessly via :func:`serialize_packet`: BOM prefix, line-ending style
    (``\\n`` vs ``\\r\\n``), fence delimiters, EOF newline, and YAML quoting /
    key order on untouched fields.

    Args:
        text: Raw file contents.
        abspath: Filesystem path the text logically lives at. Stored on the
            returned :class:`Packet` and used as the default packet id.
        pid: Stable identifier for the packet. Defaults to ``abspath.as_posix()``
            when omitted.
        fast: Read the frontmatter on the fast path (libyaml): much quicker,
            into plain Python values, with no formatting kept. Default
            ``False`` reads it into round-trip objects that keep comments,
            quoting and layout.
        strict: A value shaped like a number or date that is not a valid one
            (``2024-13-45``) is read as the text it was written as, with a
            warning naming the packet and the value. ``strict=True`` makes it
            a :class:`ParseError` instead.

    Raises:
        ParseError: When the frontmatter is not valid YAML or is not a mapping.
    """
    raw_prefix = ""
    if text.startswith(BOM):
        raw_prefix = BOM
        text = text[len(BOM) :]

    eol = _detect_eol(text)
    newline_at_eof = text.endswith(eol)

    has_fm = False
    fm_text = ""
    body = text
    fence_style = (FENCE, FENCE)

    m = _fence_pattern(eol).match(text)
    if m:
        fm_text = m.group(1) or ""
        body = text[m.end() :]
        has_fm = True

    packet_id = pid if pid is not None else abspath.as_posix()
    invalid: list[str] = []
    frontmatter = _load_yaml(fm_text if has_fm else "", fast=fast, strict=strict, invalid=invalid)
    warn_read_as_text(packet_id, invalid)

    return Packet(
        id=packet_id,
        abspath=abspath,
        frontmatter=frontmatter,
        body=body,
        raw_prefix=raw_prefix,
        fence_style=fence_style,
        eol=eol,
        newline_at_eof=newline_at_eof,
        has_frontmatter=has_fm,
    )


def parse_file(
    path: Path, *, pid: Optional[PacketId] = None, fast: bool = False, strict: bool = False
) -> Packet:
    """Read a file from disk and parse it into a :class:`Packet`.

    Convenience wrapper around :func:`parse` that opens ``path`` in text mode
    with newline translation disabled, so the original line endings survive
    into the returned packet. The same round-trip guarantees as :func:`parse`
    apply.

    Args:
        path: Path to the file to read.
        pid: Stable identifier for the packet. Defaults to ``path.as_posix()``
            when omitted, which is suitable for standalone parser use; pass an
            explicit workspace-relative id when loading inside a
            :class:`~fmql.workspace.Workspace`.
        fast: As for :func:`parse`.
        strict: As for :func:`parse`.

    Raises:
        ParseError: When the frontmatter is not valid YAML or is not a mapping.
        OSError: When the file cannot be opened.
    """
    with open(path, "r", encoding="utf-8", newline="") as f:
        text = f.read()
    return parse(text, abspath=path, pid=pid, fast=fast, strict=strict)


def serialize_packet(
    packet: Packet,
    *,
    frontmatter: Optional[dict[str, Any]] = None,
    body: Optional[str] = None,
    force_frontmatter: Optional[bool] = None,
    fast: bool = False,
) -> str:
    """Serialize a :class:`Packet` back to a string.

    Round-trips byte-exactly when ``packet`` is unmodified: BOM prefix, line
    endings, fence delimiters, EOF newline, and YAML quoting / key order on
    untouched fields are all preserved. Re-exported at the top level as
    :func:`fmql.serialize`.

    Args:
        packet: The packet to serialize.
        frontmatter: Optional override for the frontmatter mapping. When
            provided, the original ``packet.frontmatter`` is ignored. Useful
            when applying an in-place edit without mutating the parsed packet.
        body: Optional override for the markdown body. When provided, the
            original ``packet.body`` is ignored.
        force_frontmatter: Override the heuristic that decides whether to emit
            a frontmatter block at all. ``None`` (default) emits a block when
            the source had one or when the (effective) frontmatter is
            non-empty; ``True`` always emits; ``False`` never emits.
        fast: Write the frontmatter on the fast path (libyaml): much quicker,
            same values, but no comments, quoting or layout are kept. Default
            ``False`` writes it with the round-trip writer, which keeps the
            formatting that the frontmatter's round-trip objects hold; plain
            values (as read with ``fast=True``) are written as plain YAML.
    """
    fm = packet.frontmatter if frontmatter is None else frontmatter
    b = packet.body if body is None else body
    eol = packet.eol

    if force_frontmatter is None:
        emit_fm = len(fm) > 0 or packet.has_frontmatter
    else:
        emit_fm = force_frontmatter

    if not emit_fm:
        out = packet.raw_prefix + b
    else:
        if len(fm) == 0:
            yaml_text = ""
        else:
            yaml_text = dump_fast(fm) if fast else dump_round_trip(fm)
            if eol != "\n":
                yaml_text = yaml_text.replace("\n", eol)
        out = packet.raw_prefix + FENCE + eol + yaml_text + FENCE + eol + b

    if packet.newline_at_eof:
        if not out.endswith(eol):
            out += eol
    else:
        if out.endswith(eol):
            out = out[: -len(eol)]

    return out
