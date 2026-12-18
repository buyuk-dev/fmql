from __future__ import annotations

import re
from pathlib import Path

import pytest

from fmql.errors import ParseError
from fmql.query import Query
from fmql.workspace import Workspace


def test_scans_all_md(make_workspace):
    ws = make_workspace(
        {
            "a.md": {"frontmatter": {"x": 1}},
            "sub/b.md": {"frontmatter": {"y": 2}},
        }
    )
    assert set(ws.packets.keys()) == {"a.md", "sub/b.md"}


def test_packet_id_is_posix_relative(make_workspace):
    ws = make_workspace(
        {
            "nested/dir/deep.md": {"frontmatter": {"x": 1}},
        }
    )
    assert "nested/dir/deep.md" in ws.packets


def test_skips_non_matching_glob(tmp_path: Path):
    (tmp_path / "a.md").write_text("---\nx: 1\n---\nbody\n", encoding="utf-8")
    (tmp_path / "b.txt").write_text("not markdown\n", encoding="utf-8")
    ws = Workspace(tmp_path)
    assert list(ws.packets.keys()) == ["a.md"]


def test_bad_yaml_skipped_with_warning(tmp_path: Path):
    (tmp_path / "good.md").write_text("---\nx: 1\n---\n", encoding="utf-8")
    (tmp_path / "bad.md").write_text("---\nx: :\n---\n", encoding="utf-8")
    with pytest.warns(UserWarning):
        ws = Workspace(tmp_path)
    assert "good.md" in ws.packets
    assert "bad.md" not in ws.packets


@pytest.mark.parametrize(
    "fast, got", [(False, "CommentedSeq"), (True, "list")], ids=["read", "fast read"]
)
def test_frontmatter_that_is_not_a_mapping_skipped_with_warning(
    tmp_path: Path, fast: bool, got: str
):
    (tmp_path / "good.md").write_text("---\nx: 1\n---\n", encoding="utf-8")
    (tmp_path / "bad.md").write_text("---\n- a\n- b\n---\n", encoding="utf-8")
    message = f"skipped bad.md: frontmatter must be a YAML mapping, got {got}"
    with pytest.warns(UserWarning, match=f"^{re.escape(message)}$"):
        ws = Workspace(tmp_path, fast=fast)
    assert list(ws.packets) == ["good.md"]
    assert ws.packets["good.md"].frontmatter == {"x": 1}


def _write_invalid_value(tmp_path: Path) -> None:
    (tmp_path / "good.md").write_text("---\nx: 1\n---\n", encoding="utf-8")
    (tmp_path / "bad.md").write_text("---\nx: 2024-13-45\n---\n", encoding="utf-8")


def test_invalid_number_or_date_read_as_text_with_warning(tmp_path: Path):
    _write_invalid_value(tmp_path)
    message = "bad.md: '2024-13-45' is not a valid number or date; read as text"
    with pytest.warns(UserWarning, match=re.escape(message)):
        ws = Workspace(tmp_path)
    assert sorted(ws.packets) == ["bad.md", "good.md"]
    assert ws.packets["bad.md"].frontmatter == {"x": "2024-13-45"}


def test_strict_scan_skips_file_with_invalid_number_or_date(tmp_path: Path):
    _write_invalid_value(tmp_path)
    message = "skipped bad.md: '2024-13-45' is not a valid number or date (strict mode)"
    with pytest.warns(UserWarning, match=re.escape(message)):
        ws = Workspace(tmp_path, strict=True)
    assert list(ws.packets) == ["good.md"]
    with pytest.warns(UserWarning, match=re.escape(message)):
        ws.rescan()
    assert list(ws.packets) == ["good.md"]


def test_strict_applies_to_workspace_config(tmp_path: Path):
    (tmp_path / "WORKSPACE.md").write_text("---\nfmql: {}\nx: 0x_\n---\n", encoding="utf-8")
    with pytest.warns(UserWarning, match="WORKSPACE.md: '0x_'"):
        Workspace(tmp_path)
    with pytest.raises(ParseError, match="strict mode"):
        Workspace(tmp_path, strict=True)


def test_no_frontmatter_file_still_indexed(make_workspace):
    ws = make_workspace(
        {
            "plain.md": {"frontmatter": None, "body": "hi\n"},
        }
    )
    assert "plain.md" in ws.packets
    assert ws.packets["plain.md"].has_frontmatter is False


def test_rescan(make_workspace, tmp_path: Path):
    ws = make_workspace({"a.md": {"frontmatter": {"x": 1}}})
    new = ws.root / "b.md"
    new.write_text("---\ny: 2\n---\n", encoding="utf-8")
    assert "b.md" not in ws.packets
    ws.rescan()
    assert "b.md" in ws.packets


def test_missing_root_raises(tmp_path: Path):
    with pytest.raises(FileNotFoundError):
        Workspace(tmp_path / "does-not-exist")


def test_scan_includes_files_in_hidden_folders(make_workspace):
    ws = make_workspace(
        {
            "a.md": {"frontmatter": {"x": 1}},
            ".x/y.md": {"frontmatter": {"y": 2}},
        }
    )
    assert set(ws.packets) == {"a.md", ".x/y.md"}
    assert set(Query(ws).all().ids()) == {"a.md", ".x/y.md"}
