from __future__ import annotations

from pathlib import Path
from typing import Optional

from fmql.errors import ConfigError, FmqlError
from fmql.keys import normalize_folder
from fmql.parser import parse_file
from fmql.resolvers import resolver_by_name
from fmql.types import Resolver

WORKSPACE_FILE = "WORKSPACE.md"
FMQL_KEY = "fmql"
DIAGNOSE_KEY = "diagnose"
DIRECTORY_LINK_INDEXES_KEY = "directory_link_indexes"
KEYS_KEY = "keys"
DEFAULT_DIRECTORY_LINK_INDEXES: tuple[str, ...] = (
    "WORKSPACE.md",
    "index.md",
    "README.md",
)


def load_workspace_config(root: Path, *, fast: bool = False, strict: bool = False) -> dict:
    """Return the ``fmql:`` block from ``<root>/WORKSPACE.md``.

    Returns ``{}`` if the file is absent, has no frontmatter, or has no ``fmql`` key.
    ``fast`` and ``strict`` are as for :func:`~fmql.parser.parse`.
    """
    path = root / WORKSPACE_FILE
    if not path.is_file():
        return {}
    packet = parse_file(path, pid=WORKSPACE_FILE, fast=fast, strict=strict)
    cfg = packet.as_plain().get(FMQL_KEY)
    return dict(cfg) if isinstance(cfg, dict) else {}


def build_resolvers_from_config(
    cfg: dict,
) -> tuple[dict[str, Resolver], Optional[Resolver]]:
    """Translate a config dict into a per-field resolver map and optional default."""
    raw_resolvers = cfg.get("resolvers") or {}
    if not isinstance(raw_resolvers, dict):
        raw_resolvers = {}
    resolvers: dict[str, Resolver] = {
        str(field): resolver_by_name(str(name)) for field, name in raw_resolvers.items()
    }
    default: Optional[Resolver] = None
    if "default_resolver" in cfg:
        default = resolver_by_name(str(cfg["default_resolver"]))
    return resolvers, default


def read_diagnose_flag(cfg: dict) -> bool:
    if DIAGNOSE_KEY not in cfg:
        return False
    value = cfg[DIAGNOSE_KEY]
    if not isinstance(value, bool):
        raise FmqlError(
            f"WORKSPACE.md: fmql.{DIAGNOSE_KEY} must be a boolean, got {type(value).__name__}"
        )
    return value


def read_directory_link_indexes(cfg: dict) -> tuple[str, ...]:
    """Return the workspace's ordered list of directory-link index filenames.

    Defaults to ``("WORKSPACE.md", "index.md", "README.md")`` when the key is
    absent: ``WORKSPACE.md`` first to honor fmql's section-root convention,
    ``index.md`` / ``README.md`` to cover imported mkdocs / GitHub-rendered
    corpora without forcing the author to rewrite their links.
    """
    if DIRECTORY_LINK_INDEXES_KEY not in cfg:
        return DEFAULT_DIRECTORY_LINK_INDEXES
    value = cfg[DIRECTORY_LINK_INDEXES_KEY]
    if not isinstance(value, list):
        raise ConfigError(
            f"WORKSPACE.md: fmql.{DIRECTORY_LINK_INDEXES_KEY} must be a list, "
            f"got {type(value).__name__}"
        )
    if not value:
        raise ConfigError(
            f"WORKSPACE.md: fmql.{DIRECTORY_LINK_INDEXES_KEY} must be a non-empty list"
        )
    out: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item:
            raise ConfigError(
                f"WORKSPACE.md: fmql.{DIRECTORY_LINK_INDEXES_KEY} items must be "
                f"non-empty strings, got {item!r}"
            )
        out.append(item)
    return tuple(out)


def read_keys(cfg: dict) -> dict[str, str]:
    """Return the workspace's ``{folder: key field}`` map from ``fmql.keys``.

    Empty when the key is absent. Folders are normalized as
    :func:`~fmql.keys.normalize_folder` does, so ``spec/`` and ``./spec`` are ``spec``,
    and two entries for one folder are refused: one of them would be dropped.
    """
    if KEYS_KEY not in cfg:
        return {}
    value = cfg[KEYS_KEY]
    if not isinstance(value, dict):
        raise ConfigError(
            f"WORKSPACE.md: fmql.{KEYS_KEY} must be a mapping of folders to field names, "
            f"got {type(value).__name__}"
        )
    keys: dict[str, str] = {}
    for folder, field in value.items():
        if not isinstance(folder, str) or not isinstance(field, str) or not field:
            raise ConfigError(
                f"WORKSPACE.md: fmql.{KEYS_KEY} must map each folder to a field name, "
                f"got {folder!r}: {field!r}"
            )
        normalized = normalize_folder(folder)
        if normalized in keys:
            raise ConfigError(
                f"WORKSPACE.md: fmql.{KEYS_KEY} has two entries for folder {normalized!r}"
            )
        keys[normalized] = field
    return keys
