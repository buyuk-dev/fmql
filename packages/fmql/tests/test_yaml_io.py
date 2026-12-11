"""The fast YAML path gives the same values as the round-trip one."""

from __future__ import annotations

import math
import subprocess
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import pytest
from ruamel.yaml.comments import CommentedMap, CommentedSeq, TaggedScalar

from fmql.packet import _to_plain, same_value
from fmql.parser import parse, parse_file
from fmql.yaml_io import LIBYAML, dump_fast, load_fast, load_round_trip

if LIBYAML:
    from fmql import yaml_libyaml

FIXTURES = Path(__file__).parent / "fixtures"
needs_libyaml = pytest.mark.skipif(not LIBYAML, reason="PyYAML built without libyaml")


def _key_order(value):
    if isinstance(value, dict):
        return [(k, _key_order(v)) for k, v in value.items()]
    if isinstance(value, list):
        return [_key_order(v) for v in value]
    return None


def assert_same_values(fast, round_trip) -> None:
    """Same values, same types, same key order."""
    expected = _to_plain(round_trip)
    actual = _to_plain(fast)
    assert same_value(actual, expected), (actual, expected)
    assert _key_order(actual) == _key_order(expected)


# YAML the libyaml path must read itself, with the round-trip loader's values.
FAST_PATH_CASES = {
    "strings": "a: hello\nb: 'single'\nc: \"double\"\nd: 'with: colon'\ne: a b  c",
    "yaml-1.1 booleans stay strings": "a: yes\nb: No\nc: on\nd: OFF\ne: y\nf: n",
    "booleans": "a: true\nb: False\nc: TRUE",
    "nulls": "a: ~\nb: null\nc: Null\nd: NULL\ne:",
    "leading-zero int is decimal": "id: 0023\nneg: -007",
    "ints": "a: 0\nb: -12\nc: +12\nd: 1_000\ne: 0o17\nf: 0x1F\ng: 0b101\nh: 12345678901234567890",
    "floats": "a: 1.5\nb: 1e3\nc: 1.0e+3\nd: -2E-2\ne: .5\nf: 12.\ng: 1_000.5",
    "special floats": "a: .inf\nb: -.Inf\nc: +.INF\nd: .nan",
    "sexagesimal stays string": "a: 1:20\nb: 190:20:30.15",
    "dates": "a: 2024-01-31\nb: 2024-1-1 1:02:03",
    "datetimes": (
        "a: 2024-01-31T10:20:30\n"
        "b: 2024-01-31 10:20:30.123456789\n"
        "c: 2024-01-31T10:20:30Z\n"
        "d: 2024-01-31T10:20:30+02:00\n"
        "e: 2024-01-31 10:20:30 -5"
    ),
    "non-string keys": "1: one\n2.5: f\nnull: n\n2024-01-01: d\nfalse: b",
    "block scalars": "a: |\n  one\n   two\n\nb: >-\n  folded\n  line\n\n  para\nc: |+\n  keep\n\n",
    "multi-line plain": "a: one\n  two\n\n  three",
    "flow collections": "a: [x, 1, {b: c}, [d]]\nb: {}\nc: []",
    "block collections": "a:\n  - x\n  - b: c\n    d: [1, 2]\nnested:\n  deeper:\n    deepest: 1",
    "anchors and aliases": "a: &x [1, 2]\nb: *x\nc: &s scalar\nd: *s",
    "anchored scalars": "a: &t true\nb: *t\nc: &i 7\nd: &f 1.5\ne: &d 2024-01-31",
    "unicode and escapes": "a: \"é\\x41\\t\\u263A\"\nb: 🎉 zażółć\nc: 'it''s'",
    "comments": "# top\na: 1  # trailing\n# between\nb: [1, 2]  # more",
    "mid-token bang is no tag": "a: hello!\nb: wow!world",
    "crlf": "a: 1\r\nb: |\r\n  x\r\n  y\r\nc: two",
    "document markers": "a: 1\n...\n",
}

# YAML only the round-trip loader reads right; the fast path defers to it.
DEFERRED_CASES = {
    "explicit core tag": "a: !!str 12\nb: !!int '7'",
    "custom tag": "a: !custom value",
    "binary tag": "a: !!binary aGk=",
    "merge key": "base: &b {x: 1, y: 2}\nchild:\n  <<: *b\n  y: 3",
    "complex key": "? [a, b]\n: c",
    "value indicator": "a: =",
    "line separator in plain scalar": "a: x\u2028y",
    "next line in plain scalar": "a: x\x85y",
}


# Scalars the resolver takes for numbers or dates that are not: the round-trip
# loader raises on them, and the fast path leaves them to it.
MALFORMED_SCALARS = ["a: -_", "a: 0x_", "a: ._", "a: 2024-13-45", "a: 2024-02-30 10:00:00"]


@pytest.mark.parametrize("text", FAST_PATH_CASES.values(), ids=FAST_PATH_CASES.keys())
def test_fast_path_reads_round_trip_values(text: str) -> None:
    assert_same_values(load_fast(text), load_round_trip(text))


@needs_libyaml
@pytest.mark.parametrize("text", FAST_PATH_CASES.values(), ids=FAST_PATH_CASES.keys())
def test_libyaml_reads_these_itself(text: str) -> None:
    assert_same_values(yaml_libyaml.load(text), load_round_trip(text))


@pytest.mark.parametrize("text", DEFERRED_CASES.values(), ids=DEFERRED_CASES.keys())
def test_unsupported_text_reads_as_round_trip_reads_it(text: str) -> None:
    fast, round_trip = load_fast(text), load_round_trip(text)
    assert repr(_to_plain(fast)) == repr(_to_plain(round_trip))


@needs_libyaml
@pytest.mark.parametrize("text", DEFERRED_CASES.values(), ids=DEFERRED_CASES.keys())
def test_libyaml_leaves_unsupported_text_to_round_trip(text: str) -> None:
    with pytest.raises(yaml_libyaml.Unsupported):
        yaml_libyaml.load(text)


@pytest.mark.parametrize("text", MALFORMED_SCALARS)
def test_malformed_scalar_raises_what_round_trip_raises(text: str) -> None:
    with pytest.raises(Exception) as rt_error:
        load_round_trip(text)
    with pytest.raises(type(rt_error.value)):
        load_fast(text)


@needs_libyaml
@pytest.mark.parametrize("text", MALFORMED_SCALARS)
def test_libyaml_leaves_malformed_scalars_to_round_trip(text: str) -> None:
    with pytest.raises(yaml_libyaml.Unsupported):
        yaml_libyaml.load(text)


@needs_libyaml
def test_fault_in_fast_reader_surfaces(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(loader, node):
        raise RuntimeError("fault")

    constructors = yaml_libyaml._Constructor.yaml_constructors
    monkeypatch.setitem(constructors, "tag:yaml.org,2002:bool", broken)
    with pytest.raises(RuntimeError, match="fault"):
        load_fast("a: true")
    with pytest.raises(RuntimeError, match="fault"):
        parse("---\na: true\n---\n", abspath=Path("note.md"))


@needs_libyaml
def test_fault_in_fast_writer_surfaces(monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(dumper, data):
        raise RuntimeError("fault")

    monkeypatch.setattr(yaml_libyaml._Dumper, "represent", broken)
    with pytest.raises(RuntimeError, match="fault"):
        dump_fast({"a": 1})


@pytest.mark.parametrize(
    "text",
    ["a: 1\na: 2", "a: [1, 2", "a: b: c", "- a\nb: c", "a: 'unterminated"],
    ids=["duplicate key", "unclosed flow", "nested plain colon", "mixed", "unterminated"],
)
def test_invalid_yaml_raises_what_round_trip_raises(text: str) -> None:
    with pytest.raises(Exception) as rt_error:
        load_round_trip(text)
    with pytest.raises(type(rt_error.value)):
        load_fast(text)


def test_spot_values() -> None:
    data = load_fast("id: 0023\nf: 1e3\nyes_: yes\nd: 2024-01-31\nt: 2024-01-31T10:00:00+02:00")
    assert data["id"] == 23
    assert data["f"] == 1000.0 and isinstance(data["f"], float)
    assert data["yes_"] == "yes"
    assert data["d"] == date(2024, 1, 31)
    assert data["t"] == datetime(2024, 1, 31, 10, tzinfo=timezone(timedelta(hours=2)))
    assert type(data) is dict


def test_nan_reads_as_nan() -> None:
    assert math.isnan(load_fast("a: .NaN")["a"])


@pytest.mark.parametrize(
    "path",
    sorted(FIXTURES.rglob("*.md")),
    ids=lambda p: p.relative_to(FIXTURES).as_posix(),
)
def test_fixture_files_read_the_same_on_both_paths(path: Path) -> None:
    packet = parse_file(path)
    round_trip = load_round_trip(packet.raw_frontmatter) or {}
    assert_same_values(packet.frontmatter, round_trip)


# --- fast dump -----------------------------------------------------------------

WRITE_VALUES = {
    "strings that look like other types": {
        k: k for k in ["yes", "no", "on", "true", "null", "~", "1e3", "0123", "0o17", "1:20"]
    }
    | {"date": "2024-01-31", "eq": "=", "merge": "<<", "empty": "", "space": " x "},
    "multi-line and unicode": {"a": "one\ntwo\n", "b": "trailing  ", "c": "é 🎉", "d": "\t"},
    "numbers": {"i": -12, "big": 2**70, "f": 1.5, "e": 1e20, "inf": float("-inf"), "z": -0.0},
    "dates": {
        "d": date(2024, 1, 31),
        "naive": datetime(2024, 1, 31, 10, 20, 30, 123456),
        "aware": datetime(2024, 1, 31, 10, tzinfo=timezone(timedelta(hours=-5, minutes=-30))),
        "utc": datetime(2024, 1, 31, 10, tzinfo=timezone.utc),
    },
    "nesting": {"a": [1, {"b": [None, True]}], "m": {"n": {"o": []}}, "e": {}},
    "non-string keys": {1: "one", 2.5: "half", False: "f", None: "n", date(2024, 1, 1): "d"},
}


@pytest.mark.parametrize("values", WRITE_VALUES.values(), ids=WRITE_VALUES.keys())
def test_fast_dump_reads_back_the_same_values(values: dict) -> None:
    text = dump_fast(values)
    assert_same_values(load_round_trip(text), values)
    assert_same_values(load_fast(text), values)


def test_fast_dump_writes_round_trip_containers_as_plain() -> None:
    data = CommentedMap(a=CommentedSeq([1, 2]))
    data.fa.set_flow_style()
    assert dump_fast(data) == "a:\n- 1\n- 2\n"


def test_fast_dump_hands_unwritable_values_to_round_trip() -> None:
    text = dump_fast({"a": TaggedScalar(value="v", tag="!custom")})
    assert text == "a: !custom v\n"


# --- PyYAML without libyaml -----------------------------------------------------

NO_LIBYAML_SCRIPT = """
import sys
sys.modules["yaml._yaml"] = None  # PyYAML as built without its C library
from pathlib import Path

import fmql
from fmql import yaml_io
from fmql.cli.main import app
from fmql.parser import parse, parse_file

assert not yaml_io.LIBYAML
assert "fmql.yaml_libyaml" not in sys.modules
packet = parse_file(Path(sys.argv[1]))
print(type(packet.frontmatter).__name__, packet.as_plain())
packet.frontmatter["n"] = 24
print(packet.serialize() + packet.serialize(fast=True), end="")
"""


def test_without_libyaml_everything_takes_the_round_trip_path(tmp_path: Path) -> None:
    note = tmp_path / "note.md"
    note.write_text("---\ntitle: 'Hi'  # keep\nn: 0023\ntags: [a, b]\n---\nbody\n")
    result = subprocess.run(
        [sys.executable, "-c", NO_LIBYAML_SCRIPT, str(note)],
        capture_output=True,
        text=True,
        check=True,
    )
    written = "---\ntitle: 'Hi'  # keep\nn: 24\ntags: [a, b]\n---\nbody\n"
    assert result.stdout == (
        "CommentedMap {'title': 'Hi', 'n': 23, 'tags': ['a', 'b']}\n" + written + written
    )
