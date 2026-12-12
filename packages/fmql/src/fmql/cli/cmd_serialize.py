from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

import typer

from fmql.cli._paths import normalize_to_workspace
from fmql.cli._run import fast_option, resolve_workspace, strict_option
from fmql.document_io import (
    SerializeFormat,
    deserialize_to_markdown,
    serialize_packet_to,
)
from fmql.errors import FmqlError
from fmql.parser import parse_file


def serialize_cmd(
    path: Path = typer.Argument(..., help="Markdown file to serialize."),
    workspace: Optional[Path] = typer.Option(
        None,
        "--workspace",
        "-w",
        help=(
            "Workspace root. When given, the positional path is normalized to "
            "workspace-relative (absolute paths outside the workspace error). "
            "Omitted: opens the file directly (today's behavior)."
        ),
    ),
    fmt: SerializeFormat = typer.Option(
        SerializeFormat.json,
        "--format",
        "-f",
        help="Output format: json (default) | yaml.",
    ),
    fast: bool = fast_option(),
    strict: bool = strict_option(),
) -> None:
    try:
        target = _resolve_serialize_target(path, workspace)
        packet = parse_file(target, fast=fast, strict=strict)
        output = serialize_packet_to(packet, fmt=fmt)
    except (FmqlError, OSError) as e:
        typer.echo(f"error: {e}", err=True)
        raise typer.Exit(code=2)
    typer.echo(output, nl=False)


def _resolve_serialize_target(path: Path, workspace: Optional[Path]) -> Path:
    """Pick the on-disk file to open.

    With ``--workspace``, normalize the positional through the workspace so
    out-of-workspace absolutes fail cleanly. Without ``--workspace``, preserve
    the legacy "open whatever path you were given" behavior — serialize is a
    per-document utility and existing scripts pipe arbitrary paths into it.
    """
    if workspace is None:
        return path
    ws_root = resolve_workspace(workspace)
    rel = normalize_to_workspace(str(path), workspace_root=ws_root)
    return ws_root / rel


def deserialize_cmd(
    fmt: SerializeFormat = typer.Option(
        SerializeFormat.json,
        "--format",
        "-f",
        help="Input format: json (default) | yaml.",
    ),
    fast: bool = fast_option(),
    strict: bool = strict_option(),
) -> None:
    text = sys.stdin.read()
    try:
        output = deserialize_to_markdown(text, fmt=fmt, fast=fast, strict=strict)
    except FmqlError as e:
        typer.echo(f"error: {e}", err=True)
        raise typer.Exit(code=2)
    typer.echo(output, nl=False)
