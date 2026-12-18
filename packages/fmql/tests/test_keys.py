from __future__ import annotations

from pathlib import Path

import pytest

from fmql import KeyResolver, Workspace
from fmql.config import read_keys
from fmql.diagnostics import diagnose_wikilinks
from fmql.edges import iter_forward_targets
from fmql.errors import ConfigError
from fmql.keys import normalize_key
from fmql.resolvers import resolver_by_name
from fmql.wikilinks import WikilinkTarget, resolve_wikilink

WORKSPACE_MD = """---
fmql:
  keys:
    spec: id
    docs/decisions/: id
  resolvers:
    depends_on: key
---
"""


def _write(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)


@pytest.fixture
def ws(tmp_path: Path) -> Workspace:
    _write(
        tmp_path,
        {
            "WORKSPACE.md": WORKSPACE_MD,
            "spec/0042-alpha.md": "---\nid: '0042'\n---\nalpha\n",
            "spec/0007-beta.md": "---\nid: 7\ndepends_on: [42, '0030', 99]\n---\nsee [[42]]\n",
            "spec/sub/0042-nested.md": "---\nid: 42\n---\nnested\n",
            "docs/decisions/0030-adr.md": "---\nid: 30\n---\nadr\n",
            "other/note.md": "---\nid: 42\n---\nsee [[42]] and [[docs/decisions/30]]\n",
        },
    )
    return Workspace(tmp_path)


def _resolve(ws: Workspace, target: str, source: str):
    return resolve_wikilink(WikilinkTarget(target, target), ws, source).target


# ac-1: a folder's key field, not its subfolders'


def test_keys_are_read_from_workspace_md(ws):
    assert ws.keys == {"spec": "id", "docs/decisions": "id"}


def test_key_names_documents_of_the_folder_not_its_subfolders(ws):
    assert ws.find_by_key("spec", 42) == ["spec/0042-alpha.md"]
    assert ws.find_by_key("spec/sub", 42) == []


def test_no_keys_finds_nothing(tmp_path):
    _write(tmp_path, {"spec/a.md": "---\nid: 1\n---\n"})
    ws = Workspace(tmp_path)
    assert ws.keys == {}
    assert ws.find_by_key("spec", 1) == []


# ac-2: [[42]] in a keyed folder


def test_link_by_key_in_its_own_folder(ws):
    assert _resolve(ws, "42", "spec/0007-beta.md") == "spec/0042-alpha.md"


def test_body_link_by_key_is_a_mentions_edge(ws):
    targets = list(iter_forward_targets(ws, "spec/0007-beta.md", "mentions", ws.default_resolver))
    assert targets == ["spec/0042-alpha.md"]


def test_link_by_key_outside_a_keyed_folder_finds_nothing(ws):
    assert _resolve(ws, "42", "other/note.md") is None
    assert _resolve(ws, "42", "spec/sub/0042-nested.md") is None


def test_link_by_key_without_a_source_finds_nothing(ws):
    assert resolve_wikilink(WikilinkTarget("42", "42"), ws).target is None


# ac-3: [[folder/key]]


def test_link_by_folder_and_key(ws):
    assert _resolve(ws, "docs/decisions/30", "other/note.md") == "docs/decisions/0030-adr.md"
    assert _resolve(ws, "spec/0042", "other/note.md") == "spec/0042-alpha.md"


def test_link_by_folder_and_key_needs_a_keyed_folder(ws):
    assert _resolve(ws, "spec/sub/42", "other/note.md") is None
    assert _resolve(ws, "other/42", "other/note.md") is None


# ac-4: a path or a file name wins over a key


def test_path_and_file_name_win_over_key(tmp_path):
    _write(
        tmp_path,
        {
            "WORKSPACE.md": "---\nfmql:\n  keys:\n    spec: id\n---\n",
            "spec/0001-one.md": "---\nid: 1\n---\n",
            "spec/0002-two.md": "---\nid: 2\n---\n",
            "spec/2.md": "---\nid: 9\n---\n",
        },
    )
    ws = Workspace(tmp_path)
    assert _resolve(ws, "2", "spec/0001-one.md") == "spec/2.md"
    assert _resolve(ws, "spec/2", "spec/0001-one.md") == "spec/2.md"
    assert _resolve(ws, "0001-one", "spec/0002-two.md") == "spec/0001-one.md"
    assert _resolve(ws, "spec/0001-one.md", "spec/0002-two.md") == "spec/0001-one.md"


def test_file_name_anywhere_in_the_workspace_wins_over_key(tmp_path):
    _write(
        tmp_path,
        {
            "WORKSPACE.md": "---\nfmql:\n  keys:\n    spec: id\n---\n",
            "spec/0001-one.md": "---\nid: 1\n---\n",
            "spec/0005-five.md": "---\nid: 5\n---\n",
            "other/5.md": "---\nid: 9\n---\n",
        },
    )
    ws = Workspace(tmp_path)
    assert _resolve(ws, "5", "spec/0001-one.md") == "other/5.md"


# A whole-value frontmatter wikilink and a body embed try the key as a body link does.


def test_frontmatter_wikilink_and_embed_by_key(tmp_path):
    _write(
        tmp_path,
        {
            "WORKSPACE.md": "---\nfmql:\n  keys:\n    spec: id\n---\n",
            "spec/0042-alpha.md": "---\nid: '0042'\n---\n",
            "spec/0007-beta.md": (
                "---\nid: 7\ndepends_on: ['[[42]]']\nparent: '[[42]]'\n---\n![[42]]\n"
            ),
        },
    )
    ws = Workspace(tmp_path)
    for field in ("depends_on", "parent", "embeds"):
        targets = iter_forward_targets(ws, "spec/0007-beta.md", field, ws.default_resolver)
        assert list(targets) == ["spec/0042-alpha.md"], field


# The root folder, `.`, is keyed like any other.


def test_key_in_the_root_folder(tmp_path):
    _write(
        tmp_path,
        {
            "WORKSPACE.md": "---\nfmql:\n  keys:\n    '.': id\n---\n",
            "0001-one.md": "---\nid: 1\n---\n",
            "0002-two.md": "---\nid: 2\n---\nsee [[1]]\n",
            "spec/0001-nested.md": "---\nid: 1\n---\n",
        },
    )
    ws = Workspace(tmp_path)
    assert ws.keys == {".": "id"}
    assert ws.find_by_key(".", 1) == ["0001-one.md"]
    assert _resolve(ws, "1", "0002-two.md") == "0001-one.md"
    targets = iter_forward_targets(ws, "0002-two.md", "mentions", ws.default_resolver)
    assert list(targets) == ["0001-one.md"]


# ac-5: the `key` resolver


def test_key_resolver_by_name():
    assert isinstance(resolver_by_name("key"), KeyResolver)


def test_key_resolver_finds_values_in_its_own_folder(ws):
    resolver = ws.resolvers["depends_on"]
    assert isinstance(resolver, KeyResolver)
    targets = list(iter_forward_targets(ws, "spec/0007-beta.md", "depends_on", resolver))
    assert targets == ["spec/0042-alpha.md"]


def test_key_resolver_misses_outside_a_keyed_folder(ws):
    assert KeyResolver().resolve(42, origin="other/note.md", workspace=ws) is None


# ac-6: whole numbers match


@pytest.mark.parametrize(
    "value, expected",
    [
        (42, "42"),
        ("42", "42"),
        ("0042", "42"),
        (" 0042 ", "42"),
        ("000", "0"),
        (0, "0"),
        ("00" + "9" * 5000, "9" * 5000),
        pytest.param(int("f" * 4000, 16), None, id="int-too-long-to-print"),
        ("ab-1", "ab-1"),
        ("", None),
        (None, None),
        (True, None),
        (1.5, None),
        ([42], None),
    ],
)
def test_normalize_key(value, expected):
    assert normalize_key(value) == expected


@pytest.mark.parametrize("stored", ["42", "'42'", "'0042'"])
@pytest.mark.parametrize("raw", [42, "42", "0042"])
def test_keys_of_one_whole_number_match(tmp_path, stored, raw):
    _write(
        tmp_path,
        {
            "WORKSPACE.md": "---\nfmql:\n  keys:\n    spec: id\n---\n",
            "spec/target.md": f"---\nid: {stored}\n---\n",
        },
    )
    ws = Workspace(tmp_path)
    assert ws.find_by_key("spec", raw) == ["spec/target.md"]
    assert _resolve(ws, str(raw), "spec/target.md") == "spec/target.md"


# ac-7: a shared key picks the first by path and is ambiguous under --diagnose


def test_shared_key_picks_first_by_path_and_is_ambiguous(tmp_path):
    _write(
        tmp_path,
        {
            "WORKSPACE.md": "---\nfmql:\n  keys:\n    spec: id\n---\n",
            "spec/b.md": "---\nid: 5\n---\n",
            "spec/a.md": "---\nid: '005'\n---\n",
            "spec/c.md": "---\nid: 6\n---\nsee [[5]]\n",
        },
    )
    ws = Workspace(tmp_path)
    resolution = resolve_wikilink(WikilinkTarget("5", "5"), ws, "spec/c.md")
    assert resolution.target == "spec/a.md"
    assert resolution.candidates == ("spec/a.md", "spec/b.md")
    [diagnostic] = diagnose_wikilinks(ws, ["mentions"])
    assert diagnostic.kind == "ambiguous"
    assert diagnostic.candidates == ("spec/a.md", "spec/b.md")


# ac-8: a malformed `keys` is refused


@pytest.mark.parametrize(
    "keys_yaml",
    ["[spec, docs]", "spec", "", "\n    spec:", "\n    spec: 1", "\n    spec: ''"],
)
def test_malformed_keys_refused_at_load(tmp_path, keys_yaml):
    _write(tmp_path, {"WORKSPACE.md": f"---\nfmql:\n  keys: {keys_yaml}\n---\n"})
    with pytest.raises(ConfigError, match="WORKSPACE.md: fmql.keys"):
        Workspace(tmp_path)


def test_read_keys_absent_is_empty():
    assert read_keys({}) == {}


def test_read_keys_normalizes_folders():
    assert read_keys({"keys": {"./spec/": "id", "": "n", "/a/b": "k"}}) == {
        "spec": "id",
        ".": "n",
        "a/b": "k",
    }


def test_two_keys_entries_for_one_folder_are_refused(tmp_path):
    _write(tmp_path, {"WORKSPACE.md": "---\nfmql:\n  keys:\n    spec: id\n    spec/: num\n---\n"})
    with pytest.raises(
        ConfigError, match="WORKSPACE.md: fmql.keys has two entries for folder 'spec'"
    ):
        Workspace(tmp_path)
    with pytest.raises(ConfigError, match="'.'"):
        read_keys({"keys": {"": "id", ".": "id"}})
