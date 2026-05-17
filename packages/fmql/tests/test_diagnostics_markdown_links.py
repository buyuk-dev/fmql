from __future__ import annotations

import io

import typer

from fmql.diagnostics import (
    MarkdownLinkDiagnostic,
    diagnose_field,
    diagnose_markdown_links,
    emit_resolver_warnings,
    format_markdown_link_warning,
    maybe_emit_warnings,
)
from fmql.resolvers import RelativePathResolver


def test_diagnose_markdown_links_unresolved(obsidian_vault_ws):
    diags = diagnose_markdown_links(obsidian_vault_ws, ["mentions"])
    unresolved = sorted((d.source, d.raw) for d in diags if d.kind == "unresolved")
    # MdLinks.md has one dangling body link: [missing](DoesNotExist.md). All
    # other syntactically-valid links resolve; external / anchor / image are
    # filtered at parse time so they don't reach the diagnostic channel.
    assert unresolved == [("MdLinks.md", "DoesNotExist.md")]


def test_diagnose_markdown_links_frontmatter_property(make_workspace):
    # Whole-value [label](path) in a frontmatter list, target missing.
    ws = make_workspace(
        {
            "Hub.md": {"frontmatter": {"related": ["[s](Missing.md)"]}, "body": ""},
            "Other.md": {"frontmatter": None, "body": "other\n"},
        }
    )
    diags = diagnose_markdown_links(ws, ["related"])
    assert diags == [MarkdownLinkDiagnostic("unresolved", "Hub.md", "related", "Missing.md", ())]


def test_diagnose_markdown_links_silent_on_clean_workspace(make_workspace):
    ws = make_workspace(
        {
            "A.md": {"frontmatter": None, "body": "no markdown links\n"},
            "B.md": {"frontmatter": None, "body": "[a](A.md)\n"},
        }
    )
    assert diagnose_markdown_links(ws, ["mentions"]) == []


def test_format_markdown_link_warning_unresolved():
    d = MarkdownLinkDiagnostic("unresolved", "MdLinks.md", "mentions", "DoesNotExist.md", ())
    text = format_markdown_link_warning(d)
    assert "warning:" in text
    assert "DoesNotExist.md" in text
    assert "MdLinks.md" in text
    assert "matches no packet" in text


def test_emit_resolver_warnings_includes_markdown_link_diagnostics(obsidian_vault_ws, monkeypatch):
    buf = io.StringIO()
    monkeypatch.setattr(typer, "echo", lambda msg, err=False: buf.write(msg + "\n"))
    emit_resolver_warnings(obsidian_vault_ws, ["mentions"])
    out = buf.getvalue()
    # Body dangler surfaces through the new channel; the URL substring is
    # in the warning so the user can grep their source.
    assert "DoesNotExist.md" in out


def test_maybe_emit_warnings_silent_without_diagnose_flag(obsidian_vault_ws, monkeypatch):
    buf = io.StringIO()
    monkeypatch.setattr(typer, "echo", lambda msg, err=False: buf.write(msg + "\n"))
    maybe_emit_warnings(obsidian_vault_ws, ["mentions"], diagnose=False)
    assert buf.getvalue() == ""


def test_maybe_emit_warnings_fires_with_diagnose(obsidian_vault_ws, monkeypatch):
    buf = io.StringIO()
    monkeypatch.setattr(typer, "echo", lambda msg, err=False: buf.write(msg + "\n"))
    maybe_emit_warnings(obsidian_vault_ws, ["mentions"], diagnose=True)
    assert "DoesNotExist.md" in buf.getvalue()


def test_markdown_link_items_skipped_in_field_diagnose(make_workspace):
    # related: ["[s](A.md)"] must NOT count as "unresolved" against the
    # configured resolver — the markdown-link path handles it. Without the
    # short-circuit, diagnose_field would flag "[s](A.md)" as an unresolved
    # string (the path resolver fails on the literal text including brackets).
    ws = make_workspace(
        {
            "A.md": {"frontmatter": None, "body": "a\n"},
            "Hub.md": {"frontmatter": {"related": ["[s](A.md)"]}, "body": ""},
        }
    )
    assert diagnose_field(ws, "related", RelativePathResolver()) is None


def test_directory_link_with_no_index_surfaces_as_unresolved(make_workspace):
    # A trailing-slash link to a directory with no configured index file
    # surfaces through the generic `unresolved` diagnostic channel — a
    # kind-specific diagnostic is a separate follow-up.
    ws = make_workspace(
        {
            "gtm/notes.md": {"frontmatter": None, "body": "n\n"},
            "Hub.md": {"frontmatter": None, "body": "see [g](gtm/)\n"},
        }
    )
    diags = diagnose_markdown_links(ws, ["mentions"])
    assert diags == [MarkdownLinkDiagnostic("unresolved", "Hub.md", "mentions", "gtm/", ())]


def test_directory_link_absent_directory_surfaces_as_unresolved(make_workspace):
    # Same outcome whether the directory exists with no index or doesn't exist.
    ws = make_workspace(
        {
            "Hub.md": {"frontmatter": None, "body": "see [g](missing/)\n"},
        }
    )
    diags = diagnose_markdown_links(ws, ["mentions"])
    assert diags == [MarkdownLinkDiagnostic("unresolved", "Hub.md", "mentions", "missing/", ())]
