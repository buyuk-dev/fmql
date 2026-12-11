"""Writes keep formatting by default; ``fast=True`` trades it for speed."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

from fmql import Query, Workspace, parse, serialize
from fmql.edits import plan_append, plan_rename, plan_set
from fmql.packet import same_value
from fmql.yaml_io import load_round_trip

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


def _workspace(tmp_path: Path, text: str = FORMATTED) -> Workspace:
    (tmp_path / "note.md").write_text(text, encoding="utf-8")
    return Workspace(tmp_path)


def _read(tmp_path: Path) -> str:
    return (tmp_path / "note.md").read_text(encoding="utf-8")


def _values(text: str) -> dict:
    return parse(text, abspath=Path("note.md")).as_plain()


def test_reads_give_plain_values(tmp_path: Path) -> None:
    packet = _workspace(tmp_path).packets["note.md"]
    assert type(packet.frontmatter) is dict
    assert type(packet.frontmatter["tags"]) is list
    assert packet.raw_frontmatter.startswith("# about this note\n")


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


def test_fast_edit_writes_the_same_values_without_formatting(tmp_path: Path) -> None:
    slow_dir, fast_dir = tmp_path / "slow", tmp_path / "fast"
    for d in (slow_dir, fast_dir):
        d.mkdir()
    for d, fast in ((slow_dir, False), (fast_dir, True)):
        plan = Query(_workspace(d)).set(status="done", added=[1, "x"])
        plan.apply(confirm=False, fast=fast)

    slow, fast = _read(slow_dir), _read(fast_dir)
    assert "# keep me" in slow and "#" not in fast
    assert "tags:\n- a\n- b\n" in fast
    assert same_value(_values(fast), _values(slow))
    assert list(_values(fast)) == list(_values(slow))
    assert fast.endswith("---\nBody text.\n")


def test_fast_rename_keeps_key_position(tmp_path: Path) -> None:
    ws = _workspace(tmp_path)
    plan_rename(ws, ["note.md"], zeta="omega").apply(confirm=False, fast=True)
    assert list(_values(_read(tmp_path))) == ["title", "status", "tags", "omega", "alpha"]


def test_fast_edit_that_changes_no_value_leaves_file_alone(tmp_path: Path) -> None:
    ws = _workspace(tmp_path)
    plan = plan_set(ws, ["note.md"], status="active", zeta=1)
    report = plan.apply(confirm=False, fast=True)
    assert report.skipped == ["note.md"]
    assert _read(tmp_path) == FORMATTED


def test_fast_edit_changing_only_a_type_still_writes(tmp_path: Path) -> None:
    ws = _workspace(tmp_path)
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


def test_apply_reloads_written_packets(tmp_path: Path) -> None:
    ws = _workspace(tmp_path)
    plan_set(ws, ["note.md"], status="done").apply(confirm=False, fast=True)
    assert ws.packets["note.md"].frontmatter["status"] == "done"


def test_crlf_kept_on_fast_write(tmp_path: Path) -> None:
    path = tmp_path / "note.md"
    path.write_bytes(b"---\r\na: 1\r\n---\r\nbody\r\n")
    plan_set(Workspace(tmp_path), ["note.md"], a=2).apply(confirm=False, fast=True)
    assert path.read_bytes() == b"---\r\na: 2\r\n---\r\nbody\r\n"


def test_serialize_unmodified_packet_is_byte_exact() -> None:
    assert serialize(parse(FORMATTED, abspath=Path("note.md"))) == FORMATTED


def test_serialize_after_mutation_keeps_formatting_of_untouched_fields() -> None:
    packet = parse(FORMATTED, abspath=Path("note.md"))
    packet.frontmatter["status"] = "done"
    packet.frontmatter["tags"].append("c")
    del packet.frontmatter["alpha"]
    packet.frontmatter["new"] = "x"
    out = serialize(packet)
    assert out == (
        "---\n"
        "# about this note\n"
        "title: 'Quoted title'  # keep me\n"
        'status: "done"\n'
        "tags: [a, b, c]\n"
        "zeta: 1\n"
        "new: x\n"
        "---\n"
        "Body text.\n"
    )
    assert packet.frontmatter["tags"] == ["a", "b", "c"]


def test_serialize_after_mutation_keeps_anchors() -> None:
    packet = parse("---\nflag: &on true\nother: *on\nn: 1\n---\n", abspath=Path("note.md"))
    packet.frontmatter["n"] = 2
    assert serialize(packet) == "---\nflag: &on true\nother: *on\nn: 2\n---\n"


def test_serialize_fast_gives_same_values() -> None:
    packet = parse(FORMATTED, abspath=Path("note.md"))
    out = packet.serialize(fast=True)
    assert "#" not in out
    assert same_value(_values(out), packet.as_plain())


def test_serialize_keeps_round_trip_only_values() -> None:
    fm = "base: &b {x: 1}\nchild:\n  <<: *b\n  y: 2\nkind: !custom v\n"
    packet = parse(f"---\n{fm}---\n", abspath=Path("note.md"))
    assert serialize(packet) == f"---\n{fm}---\n"
    packet.frontmatter["new"] = 1
    assert serialize(packet) == f"---\n{fm}new: 1\n---\n"
    fast_fm = packet.serialize(fast=True).split("---\n")[1]
    assert load_round_trip(fast_fm)["kind"].tag == "!custom"


# --- comments on list items ------------------------------------------------------

LISTED = "---\ntags:\n  - a  # first\n  - b  # second\n  - c  # third\nnext: 1\n---\n"


def _edit_list(change: Callable[[list], Any], text: str = LISTED, key: str = "tags") -> str:
    """Read ``text``, change one list's values, write it back keeping formatting."""
    packet = parse(text, abspath=Path("note.md"))
    change(packet.frontmatter[key])
    return serialize(packet)


def _items(*lines: str) -> str:
    return "---\ntags:\n" + "".join(f"  - {line}\n" for line in lines) + "next: 1\n---\n"


def test_removing_a_list_item_keeps_the_other_items_comments() -> None:
    assert _edit_list(lambda tags: tags.pop(1)) == _items("a  # first", "c  # third")
    assert _edit_list(lambda tags: tags.pop(0)) == _items("b  # second", "c  # third")
    assert _edit_list(lambda tags: tags.pop()) == _items("a  # first", "b  # second")


def test_inserting_list_items_keeps_comments_on_their_items() -> None:
    def insert(tags: list) -> None:
        tags.insert(0, "z")
        tags.insert(2, "y")
        tags.append("x")

    assert _edit_list(insert) == _items("z", "a  # first", "y", "b  # second", "c  # third", "x")


def test_moving_list_items_keeps_comments_on_their_items() -> None:
    assert _edit_list(lambda tags: tags.reverse()) == _items(
        "c  # third", "b  # second", "a  # first"
    )
    assert _edit_list(lambda tags: tags.insert(0, tags.pop())) == _items(
        "c  # third", "a  # first", "b  # second"
    )


def test_changing_a_list_item_keeps_its_comment() -> None:
    assert _edit_list(lambda tags: tags.__setitem__(1, "B")) == _items(
        "a  # first", "B  # second", "c  # third"
    )


def test_comment_lines_between_items_go_with_the_item_below() -> None:
    text = (
        "---\ntags:\n  # above a\n  - a  # first\n  - b\n  # above c\n  - c  # third\n"
        "\n# after the list\nnext: 1\n---\n"
    )
    assert _edit_list(lambda tags: tags.remove("b"), text) == (
        "---\ntags:\n  # above a\n  - a  # first\n  # above c\n  - c  # third\n"
        "\n# after the list\nnext: 1\n---\n"
    )
    assert _edit_list(lambda tags: tags.append(tags.pop(0)), text) == (
        "---\ntags:\n  # above a\n  - b\n  # above c\n  - c  # third\n  - a  # first\n"
        "\n# after the list\nnext: 1\n---\n"
    )


def test_list_of_maps_keeps_comments_inside_moved_and_changed_items() -> None:
    text = "---\nitems:\n  - name: x  # cx\n    v: 1\n  - name: y  # cy\n    v: 2\n---\n"
    assert _edit_list(lambda items: items.reverse(), text, key="items") == (
        "---\nitems:\n  - name: y  # cy\n    v: 2\n  - name: x  # cx\n    v: 1\n---\n"
    )
    assert _edit_list(lambda items: items[1].update(v=3), text, key="items") == (
        "---\nitems:\n  - name: x  # cx\n    v: 1\n  - name: y  # cy\n    v: 3\n---\n"
    )


def test_edit_plan_keeps_list_comments_of_changed_packet(tmp_path: Path) -> None:
    ws = _workspace(tmp_path, LISTED)
    ws.packets["note.md"].frontmatter["tags"].remove("b")
    plan_set(ws, ["note.md"], next=2).apply(confirm=False)
    assert _read(tmp_path) == _items("a  # first", "c  # third").replace("next: 1", "next: 2")
