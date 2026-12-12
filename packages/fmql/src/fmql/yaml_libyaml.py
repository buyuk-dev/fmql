"""The fast YAML backend: PyYAML on libyaml's C parser and emitter.

Imported only when PyYAML was built with libyaml (see :mod:`fmql.yaml_io`).

:func:`load` reads YAML exactly as the round-trip loader does: YAML 1.2 plain
scalar rules, taken from ruamel's own resolver table, and ruamel's own
timestamp construction. A plain scalar shaped like a number or date that is
not a valid one (``2024-13-45``) is read as its text, as the round-trip
loader reads it. For text it cannot read the same way it raises
:class:`Unsupported` and does nothing else: any other exception is a fault
and propagates. Likewise :func:`dump` raises :class:`Unsupported` for values
it cannot write.
"""

from __future__ import annotations

import io
import re
from collections.abc import Hashable
from typing import Any

from ruamel.yaml.resolver import implicit_resolvers as _RUAMEL_IMPLICIT_RESOLVERS
from ruamel.yaml.util import create_timestamp, timestamp_regexp
from yaml.constructor import SafeConstructor
from yaml.cyaml import CEmitter, CParser
from yaml.error import YAMLError
from yaml.representer import RepresenterError, SafeRepresenter
from yaml.resolver import BaseResolver, Resolver

_MERGE_TAG = "tag:yaml.org,2002:merge"
# A "!" opening a token: an explicit tag. The round-trip loader keeps tagged
# values as tagged objects, so text with one is left to it. Matches a few
# plain strings too ("wow !"); those just take the round-trip path.
_EXPLICIT_TAG = re.compile(r"(?:^|[\s\[{,])!")


class Unsupported(Exception):
    """This backend cannot give the result the round-trip backend gives."""


# --- load ----------------------------------------------------------------------


class _Yaml12Resolver(BaseResolver):
    """Resolves plain scalars by the YAML 1.2 rules the round-trip loader uses."""


for _versions, _tag, _regexp, _first in _RUAMEL_IMPLICIT_RESOLVERS:
    if (1, 2) in _versions:
        _Yaml12Resolver.add_implicit_resolver(_tag, _regexp, _first)


def _split_sign(text: str) -> tuple[int, str]:
    if text[:1] in ("-", "+"):
        return (-1 if text[0] == "-" else 1), text[1:]
    return 1, text


class _Constructor(SafeConstructor):
    """Builds plain values equal to those the round-trip loader builds.

    Scalars reach it only through implicit (plain-scalar) resolution, since
    text with explicit tags never gets here. Any other tag is unsupported.
    """

    yaml_constructors: dict = {}

    def __init__(self) -> None:
        super().__init__()
        self.invalid: list[str] = []

    def construct_mapping(self, node: Any, deep: bool = False) -> dict:
        mapping: dict = {}
        for key_node, value_node in node.value:
            if key_node.tag == _MERGE_TAG:
                raise Unsupported("merge key")
            key = self.construct_object(key_node, deep=deep)
            if not isinstance(key, Hashable):
                raise Unsupported("collection as a key")
            if key in mapping:
                raise Unsupported(f"duplicate key {key!r}")
            mapping[key] = self.construct_object(value_node, deep=deep)
        return mapping

    def construct_yaml_bool(self, node: Any) -> bool:
        return self.construct_scalar(node).lower() == "true"

    def construct_yaml_int(self, node: Any) -> int:
        sign, text = _split_sign(self.construct_scalar(node).replace("_", ""))
        base = {"0b": 2, "0o": 8, "0x": 16}.get(text[:2])
        digits = text[2:] if base else text
        if not digits:  # "-_", "0x_"
            return self.construct_invalid(node)
        return sign * int(digits, base or 10)

    def construct_yaml_float(self, node: Any) -> float:
        sign, text = _split_sign(self.construct_scalar(node).replace("_", "").lower())
        if text == ".nan":
            return float("nan")
        if text == ".inf":
            return sign * float("inf")
        if not any(ch.isdigit() for ch in text):  # "._"
            return self.construct_invalid(node)
        return sign * float(text)

    def construct_yaml_timestamp(self, node: Any) -> Any:
        match = timestamp_regexp.match(self.construct_scalar(node))
        if match is None:
            raise Unsupported("not a timestamp")
        try:
            return create_timestamp(**match.groupdict())
        except ValueError:  # no such date: 2024-13-45
            return self.construct_invalid(node)

    def construct_invalid(self, node: Any) -> str:
        """A number or date that is not a valid one: its text, noted."""
        self.invalid.append(node.value)
        return node.value

    def construct_unsupported(self, node: Any) -> Any:
        raise Unsupported(f"tag {node.tag}")


for _name in ("null", "bool", "int", "float", "timestamp", "str", "seq", "map"):
    _Constructor.add_constructor(
        f"tag:yaml.org,2002:{_name}", getattr(_Constructor, f"construct_yaml_{_name}")
    )
_Constructor.add_constructor(None, _Constructor.construct_unsupported)


class _Loader(CParser, _Constructor, _Yaml12Resolver):
    def __init__(self, stream: str) -> None:
        CParser.__init__(self, stream)
        _Constructor.__init__(self)
        _Yaml12Resolver.__init__(self)


def load(text: str, invalid: list[str] | None = None) -> Any:
    """Load YAML into plain values, or raise :class:`Unsupported`.

    Values shaped like a number or date that are not valid ones are read as
    text and appended to ``invalid``.
    """
    if _EXPLICIT_TAG.search(text):
        raise Unsupported("explicit tag")
    loader = _Loader(text)
    try:
        data = loader.get_single_data()
        if invalid is not None:
            invalid.extend(loader.invalid)
        return data
    except YAMLError as e:  # libyaml rejects the text: the round-trip loader decides
        raise Unsupported(str(e)) from e
    finally:
        loader.dispose()


# --- dump ----------------------------------------------------------------------


class _QuotingResolver(Resolver):
    """YAML 1.1 rules plus the YAML 1.2 ones: a string either version would
    read as something else gets quoted, so every reader reads it back as a
    string."""


for _ch, _resolvers in _Yaml12Resolver.yaml_implicit_resolvers.items():
    for _tag, _regexp in _resolvers:
        _QuotingResolver.add_implicit_resolver(_tag, _regexp, [_ch])


class _Dumper(CEmitter, SafeRepresenter, _QuotingResolver):
    def __init__(self, stream: Any) -> None:
        CEmitter.__init__(self, stream, allow_unicode=True, width=10_000)
        SafeRepresenter.__init__(self, default_flow_style=False, sort_keys=False)
        _QuotingResolver.__init__(self)


# Round-trip maps and lists are written as plain ones.
_Dumper.add_multi_representer(dict, SafeRepresenter.represent_dict)
_Dumper.add_multi_representer(list, SafeRepresenter.represent_list)


def dump(data: Any) -> str:
    """Dump values in block style, or raise :class:`Unsupported` for a value
    this backend cannot write (a tagged value, say)."""
    buf = io.StringIO()
    dumper = _Dumper(buf)
    try:
        dumper.open()
        dumper.represent(data)
        dumper.close()
    except RepresenterError as e:
        raise Unsupported(str(e)) from e
    finally:
        dumper.dispose()
    return buf.getvalue()
