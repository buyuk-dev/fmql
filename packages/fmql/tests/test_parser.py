from __future__ import annotations

import re
from pathlib import Path

import pytest

from fmql.errors import ParseError
from fmql.parser import parse, parse_file


def _fake_path() -> Path:
    return Path("/tmp/fake.md")


def test_parses_simple_frontmatter():
    text = "---\nstatus: active\npriority: 3\n---\nhello\n"
    p = parse(text, pid="x.md", abspath=_fake_path())
    assert p.has_frontmatter is True
    assert p.frontmatter["status"] == "active"
    assert p.frontmatter["priority"] == 3
    assert p.body == "hello\n"
    assert p.eol == "\n"
    assert p.newline_at_eof is True


def test_no_frontmatter():
    text = "just a body\nwith two lines\n"
    p = parse(text, pid="x.md", abspath=_fake_path())
    assert p.has_frontmatter is False
    assert dict(p.frontmatter) == {}
    assert p.body == text


def test_crlf_line_endings():
    text = "---\r\nstatus: active\r\n---\r\nbody\r\n"
    p = parse(text, pid="x.md", abspath=_fake_path())
    assert p.has_frontmatter is True
    assert p.eol == "\r\n"
    assert p.body == "body\r\n"
    assert p.frontmatter["status"] == "active"


def test_bom_prefix_preserved():
    text = "\ufeff---\nstatus: a\n---\nbody\n"
    p = parse(text, pid="x.md", abspath=_fake_path())
    assert p.raw_prefix == "\ufeff"
    assert p.has_frontmatter is True
    assert p.frontmatter["status"] == "a"


def test_empty_frontmatter_block():
    text = "---\n---\nbody\n"
    p = parse(text, pid="x.md", abspath=_fake_path())
    assert p.has_frontmatter is True
    assert dict(p.frontmatter) == {}
    assert p.body == "body\n"


def test_opening_pair_of_fences_is_an_empty_frontmatter():
    # The first fence line after the opening one closes the block, so a second
    # fence right away leaves "title: x" in the body.
    text = "---\n---\ntitle: x\n---\nbody\n"
    p = parse(text, pid="x.md", abspath=_fake_path())
    assert p.has_frontmatter is True
    assert dict(p.frontmatter) == {}
    assert p.body == "title: x\n---\nbody\n"


def test_invalid_yaml_raises():
    text = "---\nstatus: : : bad\n---\nbody\n"
    with pytest.raises(ParseError):
        parse(text, pid="x.md", abspath=_fake_path())


NOT_A_MAPPING = [
    pytest.param("- a\n- b\n", False, "CommentedSeq", id="list, read"),
    pytest.param("- a\n- b\n", True, "list", id="list, fast read"),
    pytest.param("just text\n", False, "str", id="string, read"),
    pytest.param("just text\n", True, "str", id="string, fast read"),
]


@pytest.mark.parametrize("frontmatter, fast, got", NOT_A_MAPPING)
def test_frontmatter_that_is_not_a_mapping_raises(frontmatter: str, fast: bool, got: str):
    message = f"frontmatter must be a YAML mapping, got {got}"
    with pytest.raises(ParseError, match=f"^{re.escape(message)}$"):
        parse(f"---\n{frontmatter}---\nbody\n", pid="x.md", abspath=_fake_path(), fast=fast)


@pytest.mark.parametrize("fast", [False, True], ids=["read", "fast read"])
def test_parse_file_refuses_string_frontmatter(tmp_path: Path, fast: bool):
    path = tmp_path / "x.md"
    path.write_text("---\njust text\n---\nbody\n", encoding="utf-8")
    message = "frontmatter must be a YAML mapping, got str"
    with pytest.raises(ParseError, match=f"^{re.escape(message)}$"):
        parse_file(path, fast=fast)


INVALID_VALUES = ["2024-13-45", "2024-02-30 10:00:00", "-_", "0x_", "._"]


@pytest.mark.parametrize("fast", [False, True], ids=["read", "fast read"])
@pytest.mark.parametrize("value", INVALID_VALUES)
def test_invalid_number_or_date_read_as_text_with_warning(value: str, fast: bool):
    message = f"x.md: {value!r} is not a valid number or date; read as text"
    with pytest.warns(UserWarning, match=re.escape(message)):
        text = f"---\nx: {value}\ny: 1\n---\n"
        packet = parse(text, pid="x.md", abspath=_fake_path(), fast=fast)
    assert packet.frontmatter == {"x": value, "y": 1}
    assert isinstance(packet.frontmatter["x"], str)


@pytest.mark.parametrize("fast", [False, True], ids=["read", "fast read"])
@pytest.mark.parametrize("value", INVALID_VALUES)
def test_strict_makes_invalid_number_or_date_a_parse_error(value: str, fast: bool):
    message = f"{value!r} is not a valid number or date (strict mode)"
    with pytest.raises(ParseError, match=re.escape(message)):
        text = f"---\nx: {value}\n---\n"
        parse(text, pid="x.md", abspath=_fake_path(), fast=fast, strict=True)


def test_parse_file_takes_strict(tmp_path: Path):
    path = tmp_path / "x.md"
    path.write_text("---\nx: 2024-13-45\n---\n", encoding="utf-8")
    with pytest.warns(UserWarning, match="read as text"):
        assert parse_file(path).frontmatter["x"] == "2024-13-45"
    with pytest.raises(ParseError, match="strict mode"):
        parse_file(path, strict=True)


def test_explicitly_tagged_invalid_number_is_a_parse_error_even_without_strict():
    with pytest.raises(ParseError, match="'abc' is not a valid"):
        parse("---\nx: !!int abc\n---\n", pid="x.md", abspath=_fake_path())


def test_parse_file_round_trip(tmp_path: Path):
    p = tmp_path / "a.md"
    p.write_text("---\nx: 1\n---\nbody\n", encoding="utf-8")
    packet = parse_file(p, pid="a.md")
    assert packet.frontmatter["x"] == 1
    assert packet.body == "body\n"


def test_no_closing_fence_treated_as_body():
    text = "---\nstatus: active\nbody without close\n"
    p = parse(text, pid="x.md", abspath=_fake_path())
    assert p.has_frontmatter is False
    assert p.body == text


def test_body_preserved_with_trailing_content():
    text = "---\nx: 1\n---\nline one\n\nline three\n"
    p = parse(text, pid="x.md", abspath=_fake_path())
    assert p.body == "line one\n\nline three\n"
