"""The two YAML backends behind frontmatter reads and writes.

* **Round-trip** (ruamel.yaml): reads into round-trip objects that keep
  comments, quoting, flow-style lists and key order, and writes them back.
  A float it read is written back as the text it was read from. Reads and
  writes without ``fast`` go through it.
* **Fast** (:mod:`fmql.yaml_libyaml`, PyYAML on libyaml): reads into plain
  Python values and writes them without formatting. Reads and writes with
  ``fast=True`` go through it.

The fast backend gives the values the round-trip one gives. Text it does not
support (explicit tags, merge keys, duplicate keys, input libyaml rejects) is
read by the round-trip loader instead and then made plain, so it gets exactly
the values, or the error, it always got; values it cannot write go to the
round-trip dumper, made plain first. If PyYAML was built without libyaml,
every call takes that round-trip route.

Both loaders read a plain scalar shaped like a number or date that is not a
valid one (``2024-13-45``) as the text it was written as, and report it in
``invalid``; with ``strict`` it is an error (:class:`InvalidScalar`) instead.
"""

from __future__ import annotations

import io
from datetime import datetime
from typing import Any, Callable, Optional

from ruamel.yaml import YAML
from ruamel.yaml.comments import CommentedBase, CommentedMap, CommentedSeq
from ruamel.yaml.constructor import RoundTripConstructor
from ruamel.yaml.error import YAMLError
from ruamel.yaml.nodes import ScalarNode
from ruamel.yaml.representer import RoundTripRepresenter
from ruamel.yaml.scalarbool import ScalarBoolean
from ruamel.yaml.scalarfloat import ScalarFloat
from ruamel.yaml.tag import Tag
from ruamel.yaml.timestamp import TimeStamp
from yaml import __with_libyaml__ as LIBYAML

if LIBYAML:
    from fmql import yaml_libyaml


class InvalidScalar(YAMLError):
    """A number or date that is not a valid one: in strict mode, or tagged
    explicitly (``!!int abc``)."""


# --- round-trip ----------------------------------------------------------------


class InvalidScalarText(str):
    """A scalar shaped like a number or date that is not a valid one, read as
    the text it was written as. The round-trip writer writes it back as it was
    written, where a plain string would get quotes."""

    tag: str
    style: Optional[str]

    def __new__(cls, text: str, tag: str, style: Optional[str]) -> InvalidScalarText:
        obj = super().__new__(cls, text)
        obj.tag, obj.style = tag, style
        return obj

    def __reduce__(self) -> tuple:
        return type(self), (str(self), self.tag, self.style)


class _TimeStamp(TimeStamp):
    """A round-trip timestamp whose deep copy is the same value. ruamel's drops
    the microseconds and the time zone, and an edit deep-copies the
    frontmatter it changes."""

    @classmethod
    def copy_of(cls, ts: TimeStamp) -> _TimeStamp:
        fields = (ts.year, ts.month, ts.day, ts.hour, ts.minute, ts.second, ts.microsecond)
        copy = cls(*fields, ts.tzinfo, fold=ts.fold)
        copy._yaml = dict(ts._yaml)
        return copy

    def __deepcopy__(self, memo: Any) -> _TimeStamp:
        return self.copy_of(self)


# The text a round-trip float was read from. ruamel writes a float back from
# its value and layout, and truncates digits doing it (5.563696625748313e+16
# becomes 5.563696625748312e+16), so a float read is written back as it was.
_FLOAT_SOURCE = "_fmql_source"


class _RoundTripConstructor(RoundTripConstructor):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.invalid: list[str] = []

    def construct_yaml_int(self, node: Any) -> Any:
        return self._number_or_date(RoundTripConstructor.construct_yaml_int, node)

    def construct_yaml_float(self, node: Any) -> Any:
        value = self._number_or_date(RoundTripConstructor.construct_yaml_float, node)
        if isinstance(value, ScalarFloat):
            setattr(value, _FLOAT_SOURCE, node.value)
        return value

    def construct_yaml_timestamp(self, node: Any, values: Any = None) -> Any:
        value = self._number_or_date(RoundTripConstructor.construct_yaml_timestamp, node)
        return _TimeStamp.copy_of(value) if type(value) is TimeStamp else value

    def _number_or_date(self, construct: Callable[..., Any], node: Any) -> Any:
        try:
            return construct(self, node)
        except (ValueError, IndexError) as e:  # ruamel builds these unchecked: 2024-13-45, -_
            if node.tag != self.resolver.resolve(ScalarNode, node.value, (True, False)):
                raise InvalidScalar(f"{node.value!r} is not a valid {node.tag}") from e
            self.invalid.append(node.value)
            return InvalidScalarText(node.value, node.tag, node.style)


for _name in ("int", "float", "timestamp"):
    _RoundTripConstructor.add_default_constructor(_name)


class _RoundTripRepresenter(RoundTripRepresenter):
    def represent_invalid_scalar(self, data: InvalidScalarText) -> Any:
        return self.represent_scalar(data.tag, str(data), style=data.style)

    def represent_read_float(self, data: ScalarFloat) -> Any:
        source = getattr(data, _FLOAT_SOURCE, None)
        if source is None:
            return self.represent_scalar_float(data)
        anchor = data.yaml_anchor(any=True)
        return self.represent_scalar("tag:yaml.org,2002:float", source, anchor=anchor)


_RoundTripRepresenter.add_representer(
    InvalidScalarText, _RoundTripRepresenter.represent_invalid_scalar
)
_RoundTripRepresenter.add_representer(ScalarFloat, _RoundTripRepresenter.represent_read_float)
_RoundTripRepresenter.add_representer(_TimeStamp, _RoundTripRepresenter.represent_datetime)


def _make_round_trip() -> YAML:
    rt = YAML(typ="rt", pure=True)
    rt.Constructor = _RoundTripConstructor
    rt.Representer = _RoundTripRepresenter
    rt.preserve_quotes = True
    rt.width = 10_000
    rt.indent(mapping=2, sequence=4, offset=2)
    return rt


ROUND_TRIP = _make_round_trip()


def load_round_trip(text: str, *, strict: bool = False, invalid: Optional[list[str]] = None) -> Any:
    """Load YAML keeping its formatting. Raises :class:`YAMLError` for text
    that is not valid YAML.

    A value shaped like a number or date that is not a valid one is read as
    its text and appended to ``invalid``; with ``strict`` it raises
    :class:`InvalidScalar` instead.
    """
    constructor = ROUND_TRIP.constructor
    constructor.invalid = found = []
    data = ROUND_TRIP.load(text)
    return _checked(data, found, strict=strict, invalid=invalid)


def dump_round_trip(data: Any) -> str:
    buf = io.StringIO()
    ROUND_TRIP.dump(data, buf)
    return buf.getvalue()


# --- fast ----------------------------------------------------------------------


def load_fast(text: str, *, strict: bool = False, invalid: Optional[list[str]] = None) -> Any:
    """Load YAML into plain values, as :func:`load_round_trip` would read them.

    Raises what :func:`load_round_trip` raises, and handles values shaped like
    a number or date that are not valid ones as it does.
    """
    if LIBYAML:
        found: list[str] = []
        try:
            data = yaml_libyaml.load(text, found)
        except yaml_libyaml.Unsupported:
            pass
        else:
            return _checked(data, found, strict=strict, invalid=invalid)
    return plain(load_round_trip(text, strict=strict, invalid=invalid))


def dump_fast(data: Any) -> str:
    """Dump values in block style; no formatting is kept."""
    data = plain(data)
    if LIBYAML:
        try:
            return yaml_libyaml.dump(data)
        except yaml_libyaml.Unsupported:
            pass
    return dump_round_trip(data)


def plain(data: Any) -> Any:
    """``data`` without formatting: round-trip maps, lists and scalars become
    plain Python ones. Values that have no plain form (explicitly tagged
    values, ordered maps, sets) are kept as they are."""
    if isinstance(data, CommentedBase) and (
        type(data) not in (CommentedMap, CommentedSeq) or _explicit_tag(data)
    ):
        return data
    if isinstance(data, dict):
        return {plain(k): plain(v) for k, v in data.items()}
    if isinstance(data, list):
        return [plain(v) for v in data]
    if isinstance(data, (bool, ScalarBoolean)):
        return bool(data)
    for kind in (int, float, str):
        if isinstance(data, kind):
            return kind(data)
    if isinstance(data, datetime):
        return datetime.combine(data.date(), data.timetz())
    return data


def _explicit_tag(data: CommentedBase) -> bool:
    tag = getattr(data, Tag.attrib, None)
    return tag is not None and tag.value is not None


def _checked(data: Any, found: list[str], *, strict: bool, invalid: Optional[list[str]]) -> Any:
    if strict and found:
        raise InvalidScalar(f"{found[0]!r} is not a valid number or date (strict mode)")
    if invalid is not None:
        invalid.extend(found)
    return data
