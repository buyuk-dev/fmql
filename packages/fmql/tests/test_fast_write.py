"""Reads and writes both take ``fast``, default ``False``.

Without it a read gives round-trip objects and a write keeps their formatting.
With it a read gives plain values and a write keeps no formatting. A file read
with ``fast=True`` and written without it is written as plain YAML.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from ruamel.yaml.comments import CommentedMap, CommentedSeq
from ruamel.yaml.scalarstring import SingleQuotedScalarString

from fmql import Query, Workspace, parse, serialize
from fmql.edits import plan_append, plan_rename, plan_set
from fmql.packet import same_value

FORMATTED = (
    "---\n"
    "# about this note\n"
    "title: 'Quoted title'  # keep me\n"
    'status: "active"\n'
    "tags: [a, b]\n"
    "zeta: 1\n"
    "alpha: 2\n"
    "---\n"
    "Body text.\n"
)
# FORMATTED's values, written by the round-trip writer from plain values.
PLAIN_ROUND_TRIP = (
    "---\n"
    "title: Quoted title\n"
    "status: active\n"
    "tags:\n"
    "  - a\n"
    "  - b\n"
    "zeta: 1\n"
    "alpha: 2\n"
    "---\n"
    "Body text.\n"
)
# FORMATTED's values, written on the fast path.
PLAIN_FAST = PLAIN_ROUND_TRIP.replace("  - ", "- ")


def _workspace(tmp_path: Path, text: str = FORMATTED, *, fast: bool = False) -> Workspace:
    (tmp_path / "note.md").write_text(text, encoding="utf-8")
    return Workspace(tmp_path, fast=fast)


def _read(tmp_path: Path) -> str:
    return (tmp_path / "note.md").read_text(encoding="utf-8")


def _values(text: str) -> dict:
    return parse(text, abspath=Path("note.md"), fast=True).frontmatter


# --- reads -----------------------------------------------------------------------


def test_read_without_fast_gives_round_trip_objects(tmp_path: Path) -> None:
    fm = _workspace(tmp_path).packets["note.md"].frontmatter
    assert type(fm) is CommentedMap
    assert type(fm["tags"]) is CommentedSeq
    assert type(fm["title"]) is SingleQuotedScalarString


def test_fast_read_gives_plain_values(tmp_path: Path) -> None:
    fm = _workspace(tmp_path, fast=True).packets["note.md"].frontmatter
    assert fm == {
        "title": "Quoted title",
        "status": "active",
        "tags": ["a", "b"],
        "zeta": 1,
        "alpha": 2,
    }
    assert type(fm) is dict
    assert type(fm["tags"]) is list
    assert type(fm["title"]) is str


def test_fast_read_of_text_only_the_round_trip_reader_reads_gives_plain_values() -> None:
    text = "---\nbase: &b {x: 1}\nchild:\n  <<: *b\n  y: 2\nflag: &t true\nkind: !custom v\n---\n"
    fm = parse(text, abspath=Path("note.md"), fast=True).frontmatter
    assert type(fm) is dict and type(fm["child"]) is dict
    assert fm["child"] == {"x": 1, "y": 2}
    assert fm["flag"] is True
    assert fm["kind"].tag == "!custom"  # an explicit tag has no plain form


# --- writes without fast -----------------------------------------------------------


def test_edit_without_fast_keeps_comments_quoting_flow_lists_and_key_order(
    tmp_path: Path,
) -> None:
    ws = _workspace(tmp_path)
    plan_set(ws, ["note.md"], status="done").apply(confirm=False)
    plan_append(Workspace(tmp_path), ["note.md"], tags="c").apply(confirm=False)
    assert _read(tmp_path) == FORMATTED.replace('"active"', '"done"').replace("[a, b]", "[a, b, c]")


def test_rename_without_fast_keeps_position_and_comment(tmp_path: Path) -> None:
    ws = _workspace(tmp_path)
    plan_rename(ws, ["note.md"], title="heading").apply(confirm=False)
    assert "heading: 'Quoted title' # keep me\nstatus:" in _read(tmp_path)


def test_fast_read_written_without_fast_is_plain_yaml(tmp_path: Path) -> None:
    ws = _workspace(tmp_path, fast=True)
    plan_set(ws, ["note.md"], zeta=3).apply(confirm=False)
    assert _read(tmp_path) == PLAIN_ROUND_TRIP.replace("zeta: 1", "zeta: 3")


def test_serialize_writes_fast_read_as_plain_yaml() -> None:
    packet = parse(FORMATTED, abspath=Path("note.md"), fast=True)
    assert serialize(packet) == PLAIN_ROUND_TRIP


def test_serialize_unmodified_packet_is_byte_exact() -> None:
    assert serialize(parse(FORMATTED, abspath=Path("note.md"))) == FORMATTED


def test_serialize_after_mutation_keeps_anchors() -> None:
    packet = parse("---\nflag: &on true\nother: *on\nn: 1\n---\n", abspath=Path("note.md"))
    packet.frontmatter["n"] = 2
    assert serialize(packet) == "---\nflag: &on true\nother: *on\nn: 2\n---\n"


# --- fast writes ---------------------------------------------------------------------


@pytest.mark.parametrize("fast_read", [False, True], ids=["read", "fast read"])
def test_fast_write_keeps_no_formatting(tmp_path: Path, fast_read: bool) -> None:
    ws = _workspace(tmp_path, fast=fast_read)
    plan_set(ws, ["note.md"], zeta=3).apply(confirm=False, fast=True)
    assert _read(tmp_path) == PLAIN_FAST.replace("zeta: 1", "zeta: 3")


@pytest.mark.parametrize("fast_read", [False, True], ids=["read", "fast read"])
def test_serialize_fast_keeps_no_formatting(fast_read: bool) -> None:
    packet = parse(FORMATTED, abspath=Path("note.md"), fast=fast_read)
    assert packet.serialize(fast=True) == PLAIN_FAST


def test_fast_edit_writes_the_values_an_edit_without_fast_writes(tmp_path: Path) -> None:
    written = {}
    for fast in (False, True):
        (tmp_path / str(fast)).mkdir()
        plan = Query(_workspace(tmp_path / str(fast), fast=fast)).set(status="done", added=[1, "x"])
        plan.apply(confirm=False, fast=fast)
        written[fast] = _read(tmp_path / str(fast))
    assert "# keep me" in written[False] and "#" not in written[True]
    assert same_value(_values(written[True]), _values(written[False]))
    assert list(_values(written[True])) == list(_values(written[False]))


def test_fast_rename_keeps_key_position(tmp_path: Path) -> None:
    ws = _workspace(tmp_path, fast=True)
    plan_rename(ws, ["note.md"], zeta="omega").apply(confirm=False, fast=True)
    assert list(_values(_read(tmp_path))) == ["title", "status", "tags", "omega", "alpha"]


@pytest.mark.parametrize("fast_read", [False, True], ids=["read", "fast read"])
def test_fast_edit_that_changes_no_value_leaves_file_alone(tmp_path: Path, fast_read: bool) -> None:
    ws = _workspace(tmp_path, fast=fast_read)
    plan = plan_set(ws, ["note.md"], status="active", zeta=1)
    report = plan.apply(confirm=False, fast=True)
    assert report.skipped == ["note.md"]
    assert _read(tmp_path) == FORMATTED


def test_fast_edit_changing_only_a_type_still_writes(tmp_path: Path) -> None:
    ws = _workspace(tmp_path, fast=True)
    plan_set(ws, ["note.md"], zeta=True).apply(confirm=False, fast=True)
    assert _values(_read(tmp_path))["zeta"] is True


def test_fast_preview_shows_what_fast_apply_writes(tmp_path: Path) -> None:
    ws = _workspace(tmp_path)
    plan = plan_set(ws, ["note.md"], status="done")
    assert plan.preview(fast=True) != plan.preview()
    assert plan.has_changes(fast=True)
    expected = plan.compile(fast=True)[0].after
    plan.apply(confirm=False, fast=True)
    assert _read(tmp_path) == expected


@pytest.mark.parametrize("fast_read", [False, True], ids=["read", "fast read"])
def test_apply_reloads_written_packets_as_the_workspace_reads(
    tmp_path: Path, fast_read: bool
) -> None:
    ws = _workspace(tmp_path, fast=fast_read)
    plan_set(ws, ["note.md"], status="done").apply(confirm=False)
    fm = ws.packets["note.md"].frontmatter
    assert fm["status"] == "done"
    assert type(fm) is (dict if fast_read else CommentedMap)


def test_crlf_kept_on_fast_write(tmp_path: Path) -> None:
    path = tmp_path / "note.md"
    path.write_bytes(b"---\r\na: 1\r\n---\r\nbody\r\n")
    plan_set(Workspace(tmp_path, fast=True), ["note.md"], a=2).apply(confirm=False, fast=True)
    assert path.read_bytes() == b"---\r\na: 2\r\n---\r\nbody\r\n"


# --- values shaped like a number or date that are not valid ones -----------------

INVALID = "---\nwhen: 2024-13-45  # typo\nn: 1\n---\nBody.\n"


def test_write_without_fast_leaves_invalid_value_as_written(tmp_path: Path) -> None:
    with pytest.warns(UserWarning, match="'2024-13-45' is not a valid number or date"):
        ws = _workspace(tmp_path, INVALID)
        plan_set(ws, ["note.md"], n=2).apply(confirm=False)
    assert _read(tmp_path) == INVALID.replace("n: 1", "n: 2")


def test_serialize_leaves_invalid_value_as_written() -> None:
    with pytest.warns(UserWarning):
        packet = parse(INVALID, abspath=Path("note.md"))
    packet.frontmatter["n"] = 2
    assert serialize(packet) == INVALID.replace("n: 1", "n: 2")


@pytest.mark.parametrize("fast", [False, True], ids=["write", "fast write"])
def test_fast_read_writes_invalid_value_as_the_same_text(tmp_path: Path, fast: bool) -> None:
    with pytest.warns(UserWarning):
        ws = _workspace(tmp_path, INVALID, fast=True)
        assert type(ws.packets["note.md"].frontmatter["when"]) is str
        plan_set(ws, ["note.md"], n=2).apply(confirm=False, fast=fast)
    assert _read(tmp_path) == "---\nwhen: '2024-13-45'\nn: 2\n---\nBody.\n"
    assert _values(_read(tmp_path)) == {"when": "2024-13-45", "n": 2}
