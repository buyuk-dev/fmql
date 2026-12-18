"""Property tests: the contracts fmql's edits rest on, on generated documents.

* Parsing a document and writing it back gives the same bytes, whether its
  frontmatter was written by the round-trip writer or by hand.
* The fast and the round-trip YAML readers read the same values.
* A document turned into the ``{header, body}`` shape and back keeps its body
  and its header values.
* Setting one key changes no other key and not the body; with fast writes,
  setting every key to the value it has leaves the file as it was.

Runs follow the "fmql" Hypothesis profile (conftest.py): the same inputs on
every run. Each counterexample found is kept on its test as an ``@example``.
"""

from __future__ import annotations

import json
import math
import tempfile
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Optional

import pytest
from hypothesis import assume, example, given
from hypothesis import strategies as st

from fmql.document_io import from_json, from_yaml, to_json, to_yaml
from fmql.edits import plan_set
from fmql.packet import Packet, _to_plain, same_value
from fmql.parser import BOM, FENCE, parse
from fmql.workspace import Workspace
from fmql.yaml_io import LIBYAML, dump_round_trip, load_round_trip

needs_libyaml = pytest.mark.skipif(not LIBYAML, reason="PyYAML built without libyaml")

NOTE = Path("note.md")

# --- values --------------------------------------------------------------------

KEYS = st.from_regex(r"[a-z][a-z0-9_]{0,7}", fullmatch=True)

# Text that reads as a number, date, boolean or null when written plain, in
# YAML 1.2 or 1.1, or would but is not a valid one.
# fmt: off
LOOKALIKES = st.sampled_from(
    [
        "0", "-7", "+12", "017", "0x1F", "0o17", "0b101", "1_000", "-_", "0x_",
        "1.5", ".5", "5.", "1e3", "1.0e+3", "-.inf", ".NaN", "._", "12:30", "1:02:03",
        "2024-01-31", "2024-1-5", "2024-13-45", "2024-02-30",
        "2024-01-31T10:00:00Z", "2024-01-31 10:00:00.5 +02:00", "2024-13-45T10:00:00",
        "true", "False", "TRUE", "yes", "No", "on", "OFF", "y", "n",
        "null", "Null", "NULL", "~",
    ]
)
# fmt: on

# Letters, digits, punctuation, symbols and spaces: text with no control
# characters, which YAML cannot hold unescaped.
CHARS = st.characters(categories=("L", "N", "P", "S", "Zs"))
TEXT = st.text(CHARS | st.sampled_from("\n\t"), max_size=12) | LOOKALIKES

OFFSETS = st.integers(-23 * 60, 23 * 60).map(lambda m: timezone(timedelta(minutes=m)))
JSON_SCALARS = (
    st.none() | st.booleans() | st.integers() | st.floats(allow_nan=False, allow_infinity=False)
) | TEXT
YAML_SCALARS = JSON_SCALARS | st.dates() | st.datetimes(timezones=st.none() | OFFSETS)


def nested(
    scalars: st.SearchStrategy, *, list_items: Optional[st.SearchStrategy] = None
) -> st.SearchStrategy:
    """Scalars, and lists and mappings of them. A list holds ``list_items``
    when given."""
    return st.recursive(
        scalars,
        lambda children: (
            st.lists(children if list_items is None else list_items, max_size=3)
            | st.dictionaries(KEYS, children, max_size=3)
        ),
        max_leaves=8,
    )


def mappings(
    scalars: st.SearchStrategy, *, list_items: Optional[st.SearchStrategy] = None
) -> st.SearchStrategy:
    return st.dictionaries(KEYS, nested(scalars, list_items=list_items), max_size=5)


# --- hand-written values -------------------------------------------------------

# Scalars as a person writes them: plain or quoted text, and each spelling
# YAML allows for a number, boolean, null, date or timestamp.


def _single_quoted(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


PLAIN_WORDS = st.from_regex(r"[A-Za-z][A-Za-z0-9 ._/-]{0,10}[A-Za-z0-9]", fullmatch=True)
TEXT_TOKENS = (
    PLAIN_WORDS
    | LOOKALIKES
    | TEXT.filter(lambda s: "\n" not in s).map(_single_quoted)
    | TEXT.map(lambda s: json.dumps(s, ensure_ascii=False))
)
NUMBER_TOKENS = (
    st.integers().map(str)
    | st.integers(min_value=0).map(hex)
    | st.integers(min_value=0).map(oct)
    | st.floats().map(repr)
    | st.sampled_from([".inf", "-.Inf", ".nan", "1_000.5"])
)
BOOL_TOKENS = st.sampled_from(["true", "false", "True", "False", "TRUE", "FALSE"])
NULL_TOKENS = st.sampled_from(["null", "Null", "NULL", "~", ""])
DATE_TOKENS = st.dates().map(lambda d: d.isoformat())


@st.composite
def time_tokens(draw: st.DrawFn) -> str:
    """Timestamps, written each way YAML allows."""
    moment = draw(st.datetimes())
    sep = draw(st.sampled_from(["T", "t", " ", "  "]))
    fraction = draw(st.sampled_from(["", ".5", ".1234567"]))
    zone = draw(st.sampled_from(["", "Z", " Z", "+01:00", " -05:30", "+1", "-0930"]))
    return f"{moment.date().isoformat()}{sep}{moment:%H:%M:%S}{fraction}{zone}"


SCALAR_TOKENS = (
    TEXT_TOKENS | NUMBER_TOKENS | BOOL_TOKENS | NULL_TOKENS | DATE_TOKENS | time_tokens()
)


def _block(value: Any, indent: int = 0) -> list[str]:
    """``value``, a mapping or list of scalar tokens, as block-style YAML lines."""
    pad = " " * indent
    if isinstance(value, dict):
        entries = [(f"{pad}{key}:", item) for key, item in value.items()]
    else:
        entries = [(f"{pad}-", item) for item in value]
    lines = []
    for lead, item in entries:
        if isinstance(item, (dict, list)) and item:
            lines.append(lead)
            lines.extend(_block(item, indent + 2))
        else:
            token = _flow(item)
            lines.append(f"{lead} {token}" if token else lead)
    return lines


def _flow(token: Any) -> str:
    if isinstance(token, dict):
        return "{}"
    if isinstance(token, list):
        return "[]"
    return token


def yaml_text(mapping: dict[str, Any]) -> str:
    return "".join(line + "\n" for line in _block(mapping))


# Spellings the round-trip writer writes in its own way (ADR 0035): a null
# empty, a boolean in lowercase, and single-quoted text with a tab in double
# quotes. A list item it writes its own way too when it is a null, a list or a
# mapping, so a list holds none.
RESPELLED = {"null", "Null", "NULL", "~", "True", "False", "TRUE", "FALSE"}


def _kept(token: str) -> bool:
    return token not in RESPELLED and not (token.startswith("'") and "\t" in token)


KEPT_TOKENS = SCALAR_TOKENS.filter(_kept)
KEPT_LIST_ITEMS = KEPT_TOKENS.filter(bool) | st.just([]) | st.just({})


# --- documents -----------------------------------------------------------------

# Body lines: fences and near-fences among plain markdown.
BODY_LINES = st.sampled_from(["---", "--- ", "----", "", "# Title", "a: b"]) | st.text(
    CHARS, max_size=10
)


@dataclass(frozen=True)
class Doc:
    """A document and the parts it was built from. ``header`` is ``None``
    for a document with no frontmatter."""

    text: str
    header: Optional[dict[str, Any]]
    body: str


def written(scalars: st.SearchStrategy) -> st.SearchStrategy:
    """Frontmatter mappings of ``scalars`` as the round-trip writer writes
    them: pairs of the YAML text and the values."""
    return mappings(scalars).map(lambda header: (dump_round_trip(header) if header else "", header))


def hand_written() -> st.SearchStrategy:
    """Frontmatter mappings written by hand, in the spellings the round-trip
    writer keeps (ADR 0035): pairs of the YAML text and the values the
    round-trip reader reads from it."""
    texts = mappings(KEPT_TOKENS, list_items=KEPT_LIST_ITEMS).map(yaml_text)
    return texts.map(lambda text: (text, load_round_trip(text) or {}))


@st.composite
def documents(draw: st.DrawFn, frontmatters: st.SearchStrategy = written(YAML_SCALARS)) -> Doc:
    """A byte order mark or none, LF or CRLF line endings, no frontmatter or
    one of ``frontmatters`` (an empty one or a mapping), and a body of lines
    that may end without a line ending."""
    bom = draw(st.sampled_from(["", BOM]))
    eol = draw(st.sampled_from(["\n", "\r\n"]))
    frontmatter = draw(st.none() | frontmatters)
    lines = draw(st.lists(BODY_LINES, max_size=6))
    # With no frontmatter, a fence line with another after it would open one.
    while frontmatter is None and lines[:1] == [FENCE] and FENCE in lines[1:]:
        lines = lines[1:]
    body = "".join(line + eol for line in lines)
    if lines and draw(st.booleans()):
        body = body[: -len(eol)]

    if frontmatter is None:
        return Doc(bom + body, None, body)
    fm_text, header = frontmatter
    text = bom + FENCE + eol + fm_text.replace("\n", eol) + FENCE + eol + body
    return Doc(text, header, body)


def assert_same_header(actual: dict[str, Any], expected: dict[str, Any]) -> None:
    actual, expected = _to_plain(actual), _to_plain(expected)
    assert same_value(actual, expected), (actual, expected)
    assert list(actual) == list(expected)


# --- parse, then write back ----------------------------------------------------


# Byte changes the round-trip writer makes to hand-written values, kept as
# expected failures (ADR 0035).
RESPELLED_NULL = "a null is written empty: `a: ~` becomes `a:`, and `-` becomes `- `"
RESPELLED_BOOLEAN = "a boolean is written in lowercase: `a: True` becomes `a: true`"
RESPELLED_TAB = (
    "single-quoted text with a tab is written double-quoted: `'a<tab>b'` becomes `\"a\\tb\"`"
)
RESPELLED_ESCAPE = "a double-quoted escape is written as its character: `\\u00e9` becomes `é`"
COMPACT_LIST_ITEMS = "a list or mapping in a list item is written on the dash's line"


@given(documents(written(YAML_SCALARS) | hand_written()))
# An empty frontmatter, then a body with a fence line: it was read up to that
# line, taking body lines as YAML (fixed by a lazy match in the parser).
@example(Doc("---\n---\n---\n", {}, "---\n"))
@example(Doc("---\n---\n--- \n---\n", {}, "--- \n---\n"))
@example(Doc("---\n---\n----\n---\n", {}, "----\n---\n"))
# ruamel wrote a float back with its last digit truncated (fixed in yaml_io).
@example(Doc("---\na: 5.563696625748313e+16\n---\n", {"a": 5.563696625748313e16}, ""))
# Hand-written numbers and timestamps written back as ruamel writes them: `+12`
# as `12`, `-.Inf` as `-.inf`, a timestamp as isoformat (fixed in yaml_io).
@example(Doc("---\na: +12\nb: -.Inf\n---\n", {"a": 12, "b": -math.inf}, ""))
@example(
    Doc(
        "---\na: 2024-01-01t10:00:00.5\nb: 2024-01-01  10:00:00\n---\n",
        {"a": datetime(2024, 1, 1, 10, 0, 0, 500000), "b": datetime(2024, 1, 1, 10, 0, 0)},
        "",
    )
)
@example(Doc("---\na: ~\nb: null\n---\n", {"a": None, "b": None}, "")).xfail(
    raises=AssertionError, reason=RESPELLED_NULL
)
@example(Doc("---\na:\n  -\n---\n", {"a": [None]}, "")).xfail(
    raises=AssertionError, reason=RESPELLED_NULL
)
@example(Doc("---\na: True\n---\n", {"a": True}, "")).xfail(
    raises=AssertionError, reason=RESPELLED_BOOLEAN
)
@example(Doc("---\na: 'a\tb'\n---\n", {"a": "a\tb"}, "")).xfail(
    raises=AssertionError, reason=RESPELLED_TAB
)
@example(Doc('---\na: "\\u00e9"\n---\n', {"a": "é"}, "")).xfail(
    raises=AssertionError, reason=RESPELLED_ESCAPE
)
@example(Doc("---\na:\n  -\n    - x\n  -\n    b: 1\n---\n", {"a": [["x"], {"b": 1}]}, "")).xfail(
    raises=AssertionError, reason=COMPACT_LIST_ITEMS
)
def test_parsing_and_writing_back_gives_the_same_bytes(doc: Doc) -> None:
    packet = parse(doc.text, abspath=NOTE)
    assert packet.serialize() == doc.text
    assert packet.body == doc.body
    assert packet.has_frontmatter == (doc.header is not None)
    assert_same_header(packet.frontmatter, doc.header or {})


# --- the two YAML readers ------------------------------------------------------


@needs_libyaml
@given(mappings(SCALAR_TOKENS).map(yaml_text))
# The readers report invalid values in different orders: ruamel fills a nested
# mapping after the one it is in. Which values, not their order, is the contract.
@example("a0:\n  a: 2024-13-45\na: -_\n")
def test_both_yaml_readers_read_the_same_values(text: str) -> None:
    from fmql import yaml_libyaml

    fast_invalid: list[str] = []
    round_trip_invalid: list[str] = []
    # libyaml itself: load_fast falls back to the round-trip reader on text
    # libyaml refuses, which would compare that reader with itself.
    fast = yaml_libyaml.load(text, fast_invalid)
    round_trip = load_round_trip(text, invalid=round_trip_invalid)
    assert_same_header(fast or {}, round_trip or {})
    assert sorted(fast_invalid) == sorted(round_trip_invalid)


# --- the {header, body} shape --------------------------------------------------


def assert_shape_keeps_body_and_header(
    doc: Doc, text: str, load: Callable[[str], Any], rebuild: Callable[[str], Packet]
) -> None:
    """``text``, the document in the ``{header, body}`` shape, has ``header``
    exactly when the document had frontmatter, and ``rebuild`` gives back the
    body byte for byte and the header's values."""
    assert ("header" in load(text)) == (doc.header is not None)
    back = rebuild(text)
    assert back.body == doc.body
    assert back.has_frontmatter == (doc.header is not None)
    assert_same_header(back.frontmatter, doc.header or {})


@given(documents(written(JSON_SCALARS)))
def test_json_shape_keeps_body_and_header(doc: Doc) -> None:
    packet = parse(doc.text, abspath=NOTE)
    assert_shape_keeps_body_and_header(doc, to_json(packet), json.loads, from_json)


# A known bug, kept as an expected failure: the body is written as a `|` block
# (documented, README), and YAML reads each line break in a block as LF, so a
# body with CRLF line endings comes back with LF ones.
CRLF_BODY_BUG = "the YAML shape turns a body's CRLF line endings into LF"


@given(documents(written(JSON_SCALARS)).filter(lambda doc: "\r" not in doc.body))
@example(Doc("---\r\n", None, "---\r\n")).xfail(raises=AssertionError, reason=CRLF_BODY_BUG)
def test_yaml_shape_keeps_body_and_header(doc: Doc) -> None:
    packet = parse(doc.text, abspath=NOTE)
    assert_shape_keeps_body_and_header(doc, to_yaml(packet), load_round_trip, from_yaml)


# --- edits ---------------------------------------------------------------------


def _edit(doc: Doc, assignments: dict[str, Any], *, read_fast: bool, write_fast: bool) -> str:
    """The document's text after setting ``assignments``, as written to disk."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / NOTE
        path.write_bytes(doc.text.encode("utf-8"))
        ws = Workspace(Path(tmp), fast=read_fast)
        plan_set(ws, [NOTE.as_posix()], **assignments).apply(confirm=False, fast=write_fast)
        return path.read_bytes().decode("utf-8")


@pytest.mark.parametrize("fast", [False, True])
@given(documents(), KEYS, nested(YAML_SCALARS))
# A body that opens with a fence line, given a new frontmatter, once got a blank
# line before it (parser).
@example(Doc("---\n", None, "---\n"), "a", None)
# Keys that are also parameters of plan_set (they are positional-only).
@example(Doc("---\nws:\n---\n", {"ws": None}, ""), "targets", None)
# A timestamp's deep copy, made by every edit, lost its microseconds and time
# zone (fixed in yaml_io).
@example(
    Doc(
        "---\na: 2000-01-01 00:00:00.500000+00:00\n---\n",
        {"a": datetime(2000, 1, 1, 0, 0, 0, 500000, tzinfo=timezone.utc)},
        "",
    ),
    "b",
    None,
)
def test_setting_a_new_key_keeps_the_body_and_every_other_key(
    fast: bool, doc: Doc, key: str, value: Any
) -> None:
    assume(key not in (doc.header or {}))
    after = parse(_edit(doc, {key: value}, read_fast=fast, write_fast=fast), abspath=NOTE)
    assert after.body == doc.body
    assert_same_header(after.frontmatter, {**(doc.header or {}), key: value})


@pytest.mark.parametrize("read_fast", [False, True])
@given(documents().filter(lambda doc: doc.header))
def test_fast_write_of_the_same_values_leaves_the_file_unchanged(read_fast: bool, doc: Doc) -> None:
    same = parse(doc.text, abspath=NOTE, fast=read_fast).as_plain()
    assert _edit(doc, same, read_fast=read_fast, write_fast=True) == doc.text
