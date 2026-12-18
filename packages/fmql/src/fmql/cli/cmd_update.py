from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer

from fmql.cli._paths import STDIN_PATHS_MARKER, read_packet_ids_from_stdin
from fmql.cli._run import cli_guard, fast_option, resolve_workspace, run_plan, strict_option
from fmql.cypher import compile_cypher_ast, parse_cypher
from fmql.diagnostics import maybe_emit_warnings
from fmql.errors import CypherError, FmqlError
from fmql.resolvers import resolver_by_name
from fmql.workspace import Workspace


@cli_guard
def update_cmd(
    query: str = typer.Argument(..., help="Cypher subset query with a SET and/or REMOVE clause."),
    stdin_marker: Optional[str] = typer.Argument(
        None,
        help=(
            "Pass `-` to constrain the MATCH set to packet ids read from stdin "
            "(one path per line; blanks and `#` comments ignored)."
        ),
    ),
    workspace: Optional[Path] = typer.Option(
        None, "--workspace", "-w", help="Workspace root (default: cwd)."
    ),
    resolver: Optional[str] = typer.Option(
        None,
        "--resolver",
        help=(
            "Default resolver for MATCH relations: path | uuid | slug | id | key. "
            "A field's binding in WORKSPACE.md wins over it."
        ),
    ),
    diagnose: bool = typer.Option(
        False,
        "--diagnose",
        help="Emit stderr warnings for unresolved reference values.",
    ),
    dry_run: bool = typer.Option(False, "--dry-run"),
    yes: bool = typer.Option(False, "--yes"),
    fast: bool = fast_option(),
    strict: bool = strict_option(),
) -> int:
    if stdin_marker is not None and stdin_marker != STDIN_PATHS_MARKER:
        raise FmqlError(
            f"unexpected positional argument {stdin_marker!r}; "
            f"only `-` is supported (read packet ids from stdin)"
        )

    default_r = resolver_by_name(resolver) if resolver else None
    ws_root = resolve_workspace(workspace)
    ws = Workspace(ws_root, default_resolver=default_r, fast=fast, strict=strict)

    ast = parse_cypher(query)
    if not ast.set_items and not ast.remove_items:
        raise CypherError(
            "update requires a SET or REMOVE clause; use 'fmql query' for read-only queries"
        )
    if ast.returns or ast.order_by:
        raise CypherError(
            "update does not support RETURN or ORDER BY; use 'fmql query' for projections"
        )

    pre_filter_ids: Optional[frozenset[str]] = None
    if stdin_marker == STDIN_PATHS_MARKER:
        pre_filter_ids = frozenset(read_packet_ids_from_stdin(ws_root))

    execution = compile_cypher_ast(ast, ws, pre_filter_ids=pre_filter_ids)
    code = run_plan(execution.plan, dry_run=dry_run, yes=yes, fast=fast)
    if ast.pattern.rels:
        maybe_emit_warnings(ws, (rel.field for rel in ast.pattern.rels), diagnose=diagnose)
    return code
