from __future__ import annotations

import io
from pathlib import Path

import pytest

from fmql.cli._paths import normalize_to_workspace, read_packet_ids_from_stdin
from fmql.errors import FmqlError


def test_normalize_absolute_inside_workspace(tmp_path: Path):
    f = tmp_path / "tasks" / "a.md"
    f.parent.mkdir()
    f.write_text("---\n---\n", encoding="utf-8")
    assert normalize_to_workspace(str(f), workspace_root=tmp_path) == "tasks/a.md"


def test_normalize_absolute_outside_workspace_errors(tmp_path: Path):
    outside = tmp_path.parent / "outside.md"
    with pytest.raises(FmqlError, match="outside workspace"):
        normalize_to_workspace(str(outside), workspace_root=tmp_path)


def test_normalize_relative_against_cwd(tmp_path: Path):
    (tmp_path / "subdir").mkdir()
    (tmp_path / "subdir" / "x.md").write_text("---\n---\n", encoding="utf-8")
    rel = normalize_to_workspace("x.md", workspace_root=tmp_path, cwd=tmp_path / "subdir")
    assert rel == "subdir/x.md"


def test_normalize_relative_with_parent_traversal_inside_workspace(tmp_path: Path):
    (tmp_path / "a").mkdir()
    (tmp_path / "b").mkdir()
    (tmp_path / "b" / "y.md").write_text("---\n---\n", encoding="utf-8")
    rel = normalize_to_workspace("../b/y.md", workspace_root=tmp_path, cwd=tmp_path / "a")
    assert rel == "b/y.md"


def test_normalize_relative_escaping_workspace_errors(tmp_path: Path):
    (tmp_path / "inside").mkdir()
    with pytest.raises(FmqlError, match="outside workspace"):
        normalize_to_workspace("../../escape.md", workspace_root=tmp_path, cwd=tmp_path / "inside")


def test_normalize_returns_posix_form(tmp_path: Path):
    (tmp_path / "deep" / "nested").mkdir(parents=True)
    (tmp_path / "deep" / "nested" / "p.md").write_text("---\n---\n", encoding="utf-8")
    rel = normalize_to_workspace(
        str(tmp_path / "deep" / "nested" / "p.md"), workspace_root=tmp_path
    )
    assert rel == "deep/nested/p.md"
    assert "\\" not in rel


def test_normalize_never_prefixes_dot_slash(tmp_path: Path):
    (tmp_path / "f.md").write_text("---\n---\n", encoding="utf-8")
    rel = normalize_to_workspace("./f.md", workspace_root=tmp_path, cwd=tmp_path)
    assert rel == "f.md"
    assert not rel.startswith("./")


def test_normalize_empty_raises(tmp_path: Path):
    with pytest.raises(FmqlError, match="empty"):
        normalize_to_workspace("", workspace_root=tmp_path)


def test_normalize_workspace_root_itself_rejected(tmp_path: Path):
    with pytest.raises(FmqlError, match="workspace root"):
        normalize_to_workspace(str(tmp_path), workspace_root=tmp_path)


def test_normalize_resolves_symlink_into_workspace(tmp_path: Path):
    real = tmp_path / "real" / "n.md"
    real.parent.mkdir()
    real.write_text("---\n---\n", encoding="utf-8")
    link_dir = tmp_path.parent / f"{tmp_path.name}-link"
    try:
        link_dir.symlink_to(tmp_path)
    except (OSError, NotImplementedError):
        pytest.skip("symlinks unavailable on this platform")
    try:
        rel = normalize_to_workspace(str(link_dir / "real" / "n.md"), workspace_root=tmp_path)
        assert rel == "real/n.md"
    finally:
        link_dir.unlink()


def test_read_packet_ids_skips_blank_and_comment(tmp_path: Path):
    (tmp_path / "a.md").write_text("---\n---\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("---\n---\n", encoding="utf-8")
    text = "a.md\n\n# this is a comment\nb.md\n"
    ids = read_packet_ids_from_stdin(tmp_path, stream=io.StringIO(text), cwd=tmp_path)
    assert ids == ["a.md", "b.md"]


def test_read_packet_ids_dedupes_preserving_order(tmp_path: Path):
    (tmp_path / "a.md").write_text("---\n---\n", encoding="utf-8")
    (tmp_path / "b.md").write_text("---\n---\n", encoding="utf-8")
    text = "b.md\na.md\nb.md\n"
    ids = read_packet_ids_from_stdin(tmp_path, stream=io.StringIO(text), cwd=tmp_path)
    assert ids == ["b.md", "a.md"]


def test_read_packet_ids_errors_on_outside_workspace(tmp_path: Path):
    outside = tmp_path.parent / "outside.md"
    text = f"{outside}\n"
    with pytest.raises(FmqlError, match="outside workspace"):
        read_packet_ids_from_stdin(tmp_path, stream=io.StringIO(text), cwd=tmp_path)


def test_read_packet_ids_handles_empty_stream(tmp_path: Path):
    ids = read_packet_ids_from_stdin(tmp_path, stream=io.StringIO(""), cwd=tmp_path)
    assert ids == []


def test_read_packet_ids_accepts_absolute_inside_workspace(tmp_path: Path):
    (tmp_path / "nested").mkdir()
    target = tmp_path / "nested" / "c.md"
    target.write_text("---\n---\n", encoding="utf-8")
    text = f"{target}\n"
    ids = read_packet_ids_from_stdin(tmp_path, stream=io.StringIO(text), cwd=tmp_path)
    assert ids == ["nested/c.md"]


def test_read_packet_ids_defaults_cwd_to_workspace_root(tmp_path: Path, monkeypatch):
    """Stdin paths interpret relatives against workspace_root regardless of
    process cwd — required for `fmql query --format paths | fmql query -` to
    round-trip when each command runs from a different cwd."""
    (tmp_path / "tasks").mkdir()
    (tmp_path / "tasks" / "a.md").write_text("---\n---\n", encoding="utf-8")
    elsewhere = tmp_path.parent
    monkeypatch.chdir(elsewhere)
    ids = read_packet_ids_from_stdin(tmp_path, stream=io.StringIO("tasks/a.md\n"))
    assert ids == ["tasks/a.md"]
