"""Text search reads frontmatter as the YAML it is written in."""

from __future__ import annotations

from pathlib import Path

import pytest

from fmql.search.backends.grep import GrepBackend
from fmql.workspace import Workspace

NOTE = (
    "---\n"
    "role: engineering-lead\n"
    "joined: 2024-03-01\n"
    "score: 1.5\n"
    "owner: '[[team/Bob]]'\n"
    "---\n"
    "A note.\n"
)


def _search(tmp_path: Path, files: dict[str, str], text: str) -> list[str]:
    for name, content in files.items():
        (tmp_path / name).write_text(content, encoding="utf-8")
    return [hit.packet_id for hit in GrepBackend().query(text, Workspace(tmp_path))]


@pytest.mark.parametrize(
    "text",
    ["role: engineering-lead", "joined: 2024-03-01", "score: 1.5", "owner: '[[team/Bob]]'"],
)
def test_frontmatter_is_searched_as_yaml(tmp_path: Path, text: str) -> None:
    assert _search(tmp_path, {"note.md": NOTE}, text) == ["note.md"]


@pytest.mark.parametrize("text", ["datetime", "'role'", "{'"])
def test_python_repr_of_frontmatter_is_not_searched(tmp_path: Path, text: str) -> None:
    assert _search(tmp_path, {"note.md": NOTE}, text) == []


def test_frontmatter_is_found_whatever_files_come_before(tmp_path: Path) -> None:
    files = {
        "a.md": "---\nowner: '[[team/Bob]]'\n---\n",
        "b.md": "---\nscore: 1.5\n---\n",
        "c.md": "---\nrole: engineering-lead\n---\n",
    }
    assert _search(tmp_path, files, "engineering-lead") == ["c.md"]
