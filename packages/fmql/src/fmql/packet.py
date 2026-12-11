from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

from ruamel.yaml.comments import CommentedMap, CommentedSeq
from ruamel.yaml.scalarbool import ScalarBoolean

from fmql.types import PacketId


@dataclass
class Packet:
    id: PacketId
    abspath: Path
    frontmatter: dict[str, Any]
    body: str
    raw_prefix: str
    fence_style: tuple[str, str]
    eol: str
    newline_at_eof: bool
    has_frontmatter: bool
    # Source text of the frontmatter block, so writes can keep its formatting.
    raw_frontmatter: str = ""

    def as_plain(self) -> dict[str, Any]:
        return _to_plain(self.frontmatter)

    def serialize(self, *, fast: bool = False) -> str:
        from fmql.parser import serialize_packet

        return serialize_packet(self, fast=fast)


def _to_plain(value: Any) -> Any:
    if isinstance(value, CommentedMap) or isinstance(value, dict):
        return {str(k): _to_plain(v) for k, v in value.items()}
    if isinstance(value, CommentedSeq) or isinstance(value, list):
        return [_to_plain(v) for v in value]
    return value


def same_value(a: Any, b: Any) -> bool:
    """Whether two frontmatter values are the same YAML value.

    Like ``==``, except that values of different YAML types never match
    (``True`` is not ``1``, ``1`` is not ``1.0``, a date is not a datetime),
    datetimes must also agree on their UTC offset, and NaN matches NaN.
    """
    kind = _kind(a)
    if kind != _kind(b):
        return False
    if kind == "map":
        return a.keys() == b.keys() and all(same_value(a[k], b[k]) for k in a)
    if kind == "seq":
        return len(a) == len(b) and all(same_value(x, y) for x, y in zip(a, b))
    if kind == "float" and a != a:
        return b != b
    if kind == "datetime":
        return a == b and a.utcoffset() == b.utcoffset()
    return a == b


def _kind(value: Any) -> Any:
    for kind, types in _KINDS:
        if isinstance(value, types):
            return kind
    return type(value)


# Order matters: bool before int, datetime before date. The round-trip
# loader reads an anchored boolean as a ScalarBoolean, an int subclass.
_KINDS = (
    ("map", dict),
    ("seq", list),
    ("bool", (bool, ScalarBoolean)),
    ("int", int),
    ("float", float),
    ("str", str),
    ("datetime", datetime),
    ("date", date),
)
