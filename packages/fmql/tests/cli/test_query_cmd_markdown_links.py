from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from fmql.cli.main import app


def _write_vault(root: Path) -> None:
    """Vault mixing markdown inline links with body wikilinks.

    Target set chosen so:
    - ``Index.md`` body has ``[[A]]`` AND ``[a](A.md)`` to the same target —
      pinning the union/dedup semantics at the CLI layer.
    - ``Index.md`` body also has ``[b](B.md)`` (markdown-link only).
    - ``Index.md`` body has ``[missing](DoesNotExist.md)`` for the diagnose
      surface.
    - ``Hub.md`` frontmatter ``canonical: "[a](A.md)"`` for the property-typed
      whole-value form.
    """
    root.mkdir(parents=True, exist_ok=True)
    (root / "A.md").write_text("a body\n", encoding="utf-8")
    (root / "B.md").write_text("b body\n", encoding="utf-8")
    (root / "Index.md").write_text(
        "wiki: [[A]]; md: [a](A.md); other: [b](B.md); ghost: [missing](DoesNotExist.md)\n",
        encoding="utf-8",
    )
    (root / "Hub.md").write_text(
        "---\ncanonical: '[a](A.md)'\n---\n",
        encoding="utf-8",
    )


def test_cli_match_mentions_includes_markdown_links(tmp_path: Path):
    _write_vault(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        ["query", "MATCH (a)-[:mentions]->(b) RETURN a, b", "-w", str(tmp_path)],
    )
    assert result.exit_code == 0, result.output
    rows = sorted(tuple(ln.split("\t")) for ln in result.stdout.splitlines() if ln.strip())
    # A appears once (wikilink + markdown link deduped), B appears once.
    assert rows == [
        ("Index.md", "A.md"),
        ("Index.md", "B.md"),
    ]


def test_cli_follow_mentions_includes_markdown_links(tmp_path: Path):
    _write_vault(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "query",
            'MATCH (n) WHERE n._id = "Index.md" RETURN n',
            "--follow",
            "mentions",
            "--depth",
            "1",
            "-w",
            str(tmp_path),
        ],
    )
    assert result.exit_code == 0, result.output
    lines = sorted(ln for ln in result.stdout.splitlines() if ln.strip())
    assert lines == ["A.md", "B.md"]


def test_cli_match_property_name_with_markdown_link(tmp_path: Path):
    _write_vault(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        ["query", "MATCH (a)-[:canonical]->(b) RETURN a, b", "-w", str(tmp_path)],
    )
    assert result.exit_code == 0, result.output
    rows = sorted(tuple(ln.split("\t")) for ln in result.stdout.splitlines() if ln.strip())
    assert rows == [("Hub.md", "A.md")]


def test_cli_diagnose_emits_markdown_link_warning(tmp_path: Path):
    _write_vault(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "query",
            "MATCH (a)-[:mentions]->(b) RETURN a",
            "--diagnose",
            "-w",
            str(tmp_path),
        ],
    )
    assert result.exit_code == 0, result.output
    output = result.stderr or result.output
    assert "DoesNotExist.md" in output
    assert "link" in output


def test_cli_no_diagnose_no_markdown_link_warning(tmp_path: Path):
    _write_vault(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        ["query", "MATCH (a)-[:mentions]->(b) RETURN a", "-w", str(tmp_path)],
    )
    assert result.exit_code == 0, result.output
    assert "DoesNotExist.md" not in (result.stderr or result.output)
