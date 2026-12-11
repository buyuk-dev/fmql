"""The two YAML backends behind frontmatter reads and writes.

* **Round-trip** (ruamel.yaml): keeps comments, quoting, flow-style lists and
  key order. Writes that must keep formatting go through it.
* **Fast** (:mod:`fmql.yaml_libyaml`, PyYAML on libyaml): plain Python values,
  no formatting kept. Every read goes through it, and every write made with
  ``fast=True``.

The fast backend gives the values the round-trip one gives. Text it does not
support (explicit tags, merge keys, duplicate keys, input libyaml rejects) is
read by the round-trip loader instead, so it gets exactly the values, or the
error, it always got; values it cannot write go to the round-trip dumper. If
PyYAML was built without libyaml, every call takes the round-trip path.
"""

from __future__ import annotations

import io
from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError
from yaml import __with_libyaml__ as LIBYAML

if LIBYAML:
    from fmql import yaml_libyaml


def _make_round_trip() -> YAML:
    rt = YAML(typ="rt", pure=True)
    rt.preserve_quotes = True
    rt.width = 10_000
    rt.indent(mapping=2, sequence=4, offset=2)
    return rt


ROUND_TRIP = _make_round_trip()


class InvalidScalar(YAMLError):
    """A plain scalar shaped like a number or date that is not one, such as
    ``2024-13-45``."""


def load_round_trip(text: str) -> Any:
    """Load YAML keeping its formatting. Raises :class:`YAMLError` for text
    that is not valid, impossible numbers and dates included."""
    try:
        return ROUND_TRIP.load(text)
    except (ValueError, IndexError) as e:  # ruamel builds these scalars unchecked
        raise InvalidScalar(f"impossible number or date ({e})") from e


def dump_round_trip(data: Any) -> str:
    buf = io.StringIO()
    ROUND_TRIP.dump(data, buf)
    return buf.getvalue()


def load_fast(text: str) -> Any:
    """Load YAML into plain values, as :func:`load_round_trip` would read them.

    Raises what :func:`load_round_trip` raises for text that is not valid.
    """
    if LIBYAML:
        try:
            return yaml_libyaml.load(text)
        except yaml_libyaml.Unsupported:
            pass
    return load_round_trip(text)


def dump_fast(data: Any) -> str:
    """Dump values in block style; no source formatting is kept."""
    if LIBYAML:
        try:
            return yaml_libyaml.dump(data)
        except yaml_libyaml.Unsupported:
            pass
    return dump_round_trip(data)
