from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from fmql.cli.main import app


def _write(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)


def _query(root: Path, *args: str):
    return CliRunner().invoke(app, ["query", *args, "-w", str(root)])


def test_cli_follows_a_link_by_key(tmp_path: Path):
    _write(
        tmp_path,
        {
            "WORKSPACE.md": "---\nfmql:\n  keys:\n    spec: id\n---\n",
            "spec/0042-alpha.md": "---\nid: '0042'\n---\n",
            "spec/0007-beta.md": "---\nid: 7\n---\nsee [[42]]\n",
        },
    )
    result = _query(tmp_path, "MATCH (a)-[:mentions]->(b) WHERE a.id = 7 RETURN b")
    assert result.exit_code == 0, result.output
    assert result.stdout.split() == ["spec/0042-alpha.md"]


def test_cli_follows_a_link_by_a_key_of_5000_digits(tmp_path: Path):
    key = "1" * 5000
    _write(
        tmp_path,
        {
            "WORKSPACE.md": "---\nfmql:\n  keys:\n    spec: id\n---\n",
            "spec/long.md": f"---\nid: '00{key}'\n---\n",
            "spec/0007-beta.md": f"---\nid: 7\n---\nsee [[{key}]]\n",
        },
    )
    result = _query(tmp_path, "MATCH (a)-[:mentions]->(b) WHERE a.id = 7 RETURN b")
    assert result.exception is None, result.output
    assert result.exit_code == 0, result.output
    assert result.stdout.split() == ["spec/long.md"]


def test_cli_follows_a_link_by_key_next_to_a_hex_key_too_long_to_print(tmp_path: Path):
    _write(
        tmp_path,
        {
            "WORKSPACE.md": "---\nfmql:\n  keys:\n    spec: id\n---\n",
            "spec/0042-alpha.md": "---\nid: '0042'\n---\n",
            "spec/hex.md": f"---\nid: 0x{'f' * 4000}\n---\n",
            "spec/0007-beta.md": "---\nid: 7\n---\nsee [[42]]\n",
        },
    )
    result = _query(tmp_path, "MATCH (a)-[:mentions]->(b) WHERE a.id = 7 RETURN b")
    assert result.exception is None, result.output
    assert result.exit_code == 0, result.output
    assert result.stdout.split() == ["spec/0042-alpha.md"]


def test_cli_diagnose_names_both_documents_of_a_shared_key(tmp_path: Path):
    _write(
        tmp_path,
        {
            "WORKSPACE.md": "---\nfmql:\n  keys:\n    spec: id\n---\n",
            "spec/a.md": "---\nid: 5\n---\n",
            "spec/b.md": "---\nid: '005'\n---\n",
            "spec/c.md": "---\nid: 6\n---\nsee [[5]]\n",
        },
    )
    result = _query(tmp_path, "MATCH (a)-[:mentions]->(b) RETURN b", "--diagnose")
    assert result.exit_code == 0, result.output
    assert result.stdout.split() == ["spec/a.md"]
    assert (
        "wikilink [[5]] in spec/c.md (field 'mentions') is ambiguous; "
        "picked spec/a.md (alternates: spec/b.md)"
    ) in result.stderr


def test_cli_refuses_malformed_keys_naming_workspace_md(tmp_path: Path):
    _write(tmp_path, {"WORKSPACE.md": "---\nfmql:\n  keys: [spec]\n---\n"})
    result = _query(tmp_path, "MATCH (a) RETURN a")
    assert result.exit_code != 0
    assert "WORKSPACE.md: fmql.keys must be a mapping of folders to field names" in result.stderr
    assert "Traceback" not in result.output


def test_cli_diagnose_names_both_documents_of_a_shared_key_resolver_value(tmp_path: Path):
    _write(
        tmp_path,
        {
            "WORKSPACE.md": (
                "---\nfmql:\n  keys:\n    spec: id\n  resolvers:\n    depends_on: key\n---\n"
            ),
            "spec/a.md": "---\nid: 5\n---\n",
            "spec/b.md": "---\nid: '005'\n---\n",
            "spec/c.md": "---\nid: 6\ndepends_on: [5]\n---\n",
        },
    )
    result = _query(tmp_path, "MATCH (a)-[:depends_on]->(b) RETURN b", "--diagnose")
    assert result.exit_code == 0, result.output
    assert result.stdout.split() == ["spec/a.md"]
    assert (
        "warning: key 5 in spec/c.md (field 'depends_on') is ambiguous; "
        "picked spec/a.md (alternates: spec/b.md)"
    ) in result.stderr


def test_cli_diagnose_is_quiet_for_a_key_resolver_value_of_one_document(tmp_path: Path):
    _write(
        tmp_path,
        {
            "WORKSPACE.md": (
                "---\nfmql:\n  keys:\n    spec: id\n  resolvers:\n    depends_on: key\n---\n"
            ),
            "spec/a.md": "---\nid: 5\n---\n",
            "spec/c.md": "---\nid: 6\ndepends_on: ['0005']\n---\n",
        },
    )
    result = _query(tmp_path, "MATCH (a)-[:depends_on]->(b) RETURN b", "--diagnose")
    assert result.exit_code == 0, result.output
    assert result.stdout.split() == ["spec/a.md"]
    assert result.stderr == ""
