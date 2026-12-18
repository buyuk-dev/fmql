from __future__ import annotations

import warnings
from pathlib import Path
from typing import Any, Iterable, Optional

from fmql.config import (
    build_resolvers_from_config,
    load_workspace_config,
    read_diagnose_flag,
    read_directory_link_indexes,
    read_keys,
)
from fmql.edges import iter_body_targets_for_field, resolve_item
from fmql.errors import ParseError
from fmql.keys import KeyIndex, build_key_index, normalize_key
from fmql.markdown_links import MarkdownLinkTarget, parse_body_markdown_links
from fmql.packet import Packet
from fmql.parser import parse_file
from fmql.resolvers import RelativePathResolver
from fmql.types import PacketId, Resolver
from fmql.wikilinks import WikilinkTarget, parse_body_links


class Workspace:
    def __init__(
        self,
        root: str | Path,
        *,
        glob: Iterable[str] = ("**/*.md",),
        resolvers: dict[str, Resolver] | None = None,
        default_resolver: Optional[Resolver] = None,
        directory_link_indexes: Optional[Iterable[str]] = None,
        fast: bool = False,
        strict: bool = False,
    ) -> None:
        """Scan ``root`` for packets.

        By default frontmatter is read into round-trip objects, which keep the
        formatting that writes without ``fast`` preserve. With ``fast=True``
        it is read on the fast path, into plain Python values: much quicker,
        but a write keeps no formatting.

        A value shaped like a number or date that is not a valid one
        (``2024-13-45``) is read as the text it was written as, with a
        warning. With ``strict=True`` the scan skips the file instead, with a
        warning saying why.
        """
        self.root = Path(root).resolve()
        if not self.root.is_dir():
            raise FileNotFoundError(f"workspace root does not exist: {self.root}")
        self.glob: tuple[str, ...] = tuple(glob)
        self.packets: dict[PacketId, Packet] = {}
        self.fast = fast
        self.strict = strict

        file_cfg = load_workspace_config(self.root, fast=fast, strict=strict)
        file_resolvers, file_default = build_resolvers_from_config(file_cfg)
        self.resolvers: dict[str, Resolver] = {**file_resolvers, **(resolvers or {})}
        if default_resolver is None:
            default_resolver = file_default or RelativePathResolver()
        self.default_resolver: Resolver = default_resolver
        self.diagnose_default: bool = read_diagnose_flag(file_cfg)
        if directory_link_indexes is None:
            self.directory_link_indexes: tuple[str, ...] = read_directory_link_indexes(file_cfg)
        else:
            self.directory_link_indexes = tuple(directory_link_indexes)
        self.keys: dict[str, str] = read_keys(file_cfg)
        self._field_index: dict[str, dict[Any, list[PacketId]]] = {}
        self._stem_index: Optional[dict[str, list[PacketId]]] = None
        self._key_index: Optional[KeyIndex] = None
        self._reverse_cache: dict[tuple[str, int], dict[PacketId, list[PacketId]]] = {}
        self._body_wikilinks: dict[PacketId, list[WikilinkTarget]] = {}
        self._body_embeds: dict[PacketId, list[WikilinkTarget]] = {}
        self._body_markdown_links: dict[PacketId, list[MarkdownLinkTarget]] = {}
        self._scan()

    def _scan(self) -> None:
        seen: set[Path] = set()
        for pattern in self.glob:
            for p in self.root.glob(pattern):
                if not p.is_file():
                    continue
                if p in seen:
                    continue
                seen.add(p)
                pid = p.resolve().relative_to(self.root).as_posix()
                try:
                    packet = parse_file(p, pid=pid, fast=self.fast, strict=self.strict)
                except ParseError as e:
                    warnings.warn(f"skipped {pid}: {e}", stacklevel=2)
                    continue
                except OSError as e:
                    warnings.warn(f"skipped {pid}: {e}", stacklevel=2)
                    continue
                self.packets[pid] = packet
                wikilinks, embeds = parse_body_links(packet.body)
                self._body_wikilinks[pid] = wikilinks
                self._body_embeds[pid] = embeds
                self._body_markdown_links[pid] = parse_body_markdown_links(packet.body)

    def rescan(self) -> None:
        self.packets.clear()
        self._field_index.clear()
        self._stem_index = None
        self._key_index = None
        self._reverse_cache.clear()
        self._body_wikilinks.clear()
        self._body_embeds.clear()
        self._body_markdown_links.clear()
        self._scan()

    def __len__(self) -> int:
        return len(self.packets)

    def __iter__(self):
        return iter(self.packets.values())

    def __contains__(self, pid: object) -> bool:
        return pid in self.packets

    def get(self, pid: PacketId) -> Packet | None:
        return self.packets.get(pid)

    def index_by_field(self, field: str) -> dict[Any, list[PacketId]]:
        """Lazy index of {field_value: [packet_ids]}. Scalar values only."""
        cached = self._field_index.get(field)
        if cached is not None:
            return cached
        idx: dict[Any, list[PacketId]] = {}
        for pid in sorted(self.packets):
            packet = self.packets[pid]
            plain = packet.as_plain()
            if field not in plain:
                continue
            value = plain[field]
            if isinstance(value, (list, tuple, dict)):
                continue
            try:
                idx.setdefault(value, []).append(pid)
            except TypeError:
                continue
        self._field_index[field] = idx
        return idx

    def index_by_stem(self) -> dict[str, list[PacketId]]:
        """Lazy index of {Path(pid).stem: [packet_ids]}."""
        if self._stem_index is not None:
            return self._stem_index
        idx: dict[str, list[PacketId]] = {}
        for pid in sorted(self.packets):
            stem = Path(pid).stem
            idx.setdefault(stem, []).append(pid)
        self._stem_index = idx
        return idx

    def find_by_key(self, folder: str, key: Any) -> list[PacketId]:
        """Packets directly in ``folder`` whose ``fmql.keys`` field reads as ``key``, by path.

        ``folder`` is workspace-relative, as :func:`~fmql.keys.folder_of` gives it.
        Keys that read as the same whole number match (``42``, ``'0042'``).
        """
        normalized = normalize_key(key)
        if normalized is None or folder not in self.keys:
            return []
        if self._key_index is None:
            self._key_index = build_key_index(self.packets, self.keys)
        return self._key_index.get((folder, normalized), [])

    def reverse_index(self, field: str, resolver: Resolver) -> dict[PacketId, list[PacketId]]:
        """Lazy reverse adjacency; fuses body-link sources with resolver-derived ones per target."""
        key = (field, id(resolver))
        cached = self._reverse_cache.get(key)
        if cached is not None:
            return cached
        idx: dict[PacketId, list[PacketId]] = {}

        def _add(target: PacketId, src: PacketId) -> None:
            bucket = idx.setdefault(target, [])
            if src not in bucket:
                bucket.append(src)

        for src in sorted(self.packets):
            packet = self.packets[src]
            for tgt in iter_body_targets_for_field(self, src, field):
                _add(tgt, src)
            raw = packet.as_plain().get(field)
            if raw is None:
                continue
            items = raw if isinstance(raw, (list, tuple)) else [raw]
            for item in items:
                tgt = resolve_item(self, src, item, resolver)
                if tgt is not None:
                    _add(tgt, src)
        self._reverse_cache[key] = idx
        return idx

    def body_wikilinks(self, pid: PacketId) -> list[WikilinkTarget]:
        """Cached body wikilinks for a packet, populated during scan."""
        return self._body_wikilinks.get(pid, [])

    def body_embeds(self, pid: PacketId) -> list[WikilinkTarget]:
        """Cached body embeds for a packet, populated during scan."""
        return self._body_embeds.get(pid, [])

    def body_markdown_links(self, pid: PacketId) -> list[MarkdownLinkTarget]:
        """Cached body markdown inline links for a packet, populated during scan."""
        return self._body_markdown_links.get(pid, [])
