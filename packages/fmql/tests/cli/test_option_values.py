"""How `--option KEY=VALUE` values are read, seen from the backend that gets them."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from typer.testing import CliRunner

from fmql.cli.main import app


def _index_with_option(root: Path, option: str):
    return CliRunner().invoke(
        app,
        ["index", "--backend", "fake-index", "-w", str(root), "--out", "LOC", "--option", option],
    )


@pytest.mark.parametrize(
    "raw, expected",
    [
        # quoted: text, quotes removed, whatever it looks like inside
        ('"hello world"', "hello world"),
        ("'true'", "true"),
        ('"42"', "42"),
        # true, false and empty, in any case
        ("true", True),
        ("FALSE", False),
        ("null", None),
        ("none", None),
        # numbers and dates
        ("42", 42),
        ("-3", -3),
        ("1.5", 1.5),
        ("2024-01-31", date(2024, 1, 31)),
        # anything else stays text
        ("small", "small"),
        ("yes", "yes"),
        ("1.5.2", "1.5.2"),
        ("1e3", "1e3"),
        ("2024-1-31", "2024-1-31"),
        ("a=b", "a=b"),
        ("", ""),
    ],
)
def test_option_value_is_read_as(tmp_path: Path, fake_index, raw: str, expected):
    result = _index_with_option(tmp_path, f"key={raw}")
    assert result.exit_code == 0, (result.output, result.stderr)
    [build] = fake_index.builds
    assert build["options"] == {"key": expected}
    assert type(build["options"]["key"]) is type(expected)


def test_option_key_is_stripped(tmp_path: Path, fake_index):
    result = _index_with_option(tmp_path, " key =v")
    assert result.exit_code == 0, (result.output, result.stderr)
    assert [b["options"] for b in fake_index.builds] == [{"key": "v"}]


def test_option_with_empty_key_fails(tmp_path: Path, fake_index):
    result = _index_with_option(tmp_path, "=v")
    assert result.exit_code == 2
    assert result.stderr == "error: invalid --option '=v': empty key\n"
    assert fake_index.builds == []


@pytest.mark.parametrize("raw", ["[1, 2]", '{"a": 1}'])
def test_option_list_or_dict_value_says_to_quote_it(tmp_path: Path, fake_index, raw: str):
    result = _index_with_option(tmp_path, f"key={raw}")
    assert result.exit_code == 2
    assert result.stderr == (
        f"error: list/dict-shaped value {raw!r} is not supported; "
        "quote it to pass it as a string\n"
    )
    assert ":=" not in result.stderr
    assert fake_index.builds == []
