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


def test_directory_link_with_no_index_classified_as_directory_no_index(make_workspace):
    # A trailing-slash link to a directory with no configured index file
    # now classifies as `directory_no_index` with the resolved directory
    # and the list of names probed, so the author can rename a file or
    # extend the config.
    ws = make_workspace(
        {
            "gtm/notes.md": {"frontmatter": None, "body": "n\n"},
            "Hub.md": {"frontmatter": None, "body": "see [g](gtm/)\n"},
        }
    )
    diags = diagnose_markdown_links(ws, ["mentions"])
    assert diags == [
        MarkdownLinkDiagnostic(
            "directory_no_index",
            "Hub.md",
            "mentions",
            "gtm/",
            (),
            "gtm",
            ("WORKSPACE.md", "index.md", "README.md"),
        )
    ]


def test_directory_link_absent_directory_also_classified_as_directory_no_index(make_workspace):
    # Same kind whether the directory exists-without-index or doesn't exist —
    # fmql can't tell from a `.md`-only index. The message wording lets the
    # author infer (the directory probably doesn't exist if it has no packets
    # under it at all).
    ws = make_workspace(
        {
            "Hub.md": {"frontmatter": None, "body": "see [g](missing/)\n"},
        }
    )
    diags = diagnose_markdown_links(ws, ["mentions"])
    assert diags == [
        MarkdownLinkDiagnostic(
            "directory_no_index",
            "Hub.md",
            "mentions",
            "missing/",
            (),
            "missing",
            ("WORKSPACE.md", "index.md", "README.md"),
        )
    ]


def test_directory_link_carries_workspace_configured_index_names(make_workspace):
    # Custom directory_link_indexes config flows through to the diagnostic so
    # the message reflects what the resolver actually tried.
    ws = make_workspace(
        {
            "gtm/notes.md": {"frontmatter": None, "body": "n\n"},
            "Hub.md": {"frontmatter": None, "body": "see [g](gtm/)\n"},
        }
    )
    ws.directory_link_indexes = ("INDEX.md",)
    diags = diagnose_markdown_links(ws, ["mentions"])
    assert diags == [
        MarkdownLinkDiagnostic(
            "directory_no_index",
            "Hub.md",
            "mentions",
            "gtm/",
            (),
            "gtm",
            ("INDEX.md",),
        )
    ]


def test_directory_link_above_root_still_wins_over_directory_no_index(make_workspace):
    # Order pin: `above_root` fires before `directory_no_index` when a
    # trailing-slash `..` chain walks past the workspace top.
    ws = make_workspace(
        {
            "Hub.md": {"frontmatter": None, "body": "see [g](../gtm/)\n"},
        }
    )
    diags = diagnose_markdown_links(ws, ["mentions"])
    assert [d.kind for d in diags] == ["above_root"]


def test_format_directory_no_index_warning():
    d = MarkdownLinkDiagnostic(
        "directory_no_index",
        "Hub.md",
        "mentions",
        "gtm/",
        (),
        "gtm",
        ("WORKSPACE.md", "index.md", "README.md"),
    )
    text = format_markdown_link_warning(d)
    assert "Hub.md" in text
    assert "gtm/" in text  # raw URL preserved for grep
    assert "'gtm'" in text  # resolved directory shown
    assert "WORKSPACE.md, index.md, README.md" in text  # tried names listed
    assert "no index file found" in text


# ---------------------------------------------------------------------------
# Kind-specific classifier (ADR 0017): above_root, missing_leading_slash,
# outside_workspace. The `unresolved` fallback is exercised by the tests
# above; we add explicit negative pins below to ensure the new kinds don't
# overshoot.
# ---------------------------------------------------------------------------


def test_classify_above_root_for_excessive_dotdot(make_workspace):
    # Source at depth 2; three `..` segments pop past the workspace root.
    ws = make_workspace(
        {
            "notes/deep/source.md": {"frontmatter": None, "body": "[r](../../../outside.md)\n"},
        }
    )
    diags = diagnose_markdown_links(ws, ["mentions"])
    assert diags == [
        MarkdownLinkDiagnostic(
            "above_root", "notes/deep/source.md", "mentions", "../../../outside.md", (), None
        )
    ]


def test_classify_above_root_for_directory_link(make_workspace):
    # Trailing-slash directory links walk above root the same way.
    ws = make_workspace(
        {
            "notes/deep/source.md": {"frontmatter": None, "body": "[r](../../../gtm/)\n"},
        }
    )
    diags = diagnose_markdown_links(ws, ["mentions"])
    assert diags == [
        MarkdownLinkDiagnostic(
            "above_root", "notes/deep/source.md", "mentions", "../../../gtm/", (), None
        )
    ]


def test_classify_missing_leading_slash_with_suggestion(make_workspace):
    # Source-relative join doubles the prefix and dangles; workspace-rooted
    # lookup of the same raw target succeeds — the canonical
    # forgot-the-leading-slash case. Suggestion is the resolved pid (no `/`;
    # the slash is added by the formatter).
    ws = make_workspace(
        {
            "business/landscape.md": {
                "frontmatter": None,
                "body": "[r](competition/reports/foo.md)\n",
            },
            "competition/reports/foo.md": {"frontmatter": None, "body": "foo\n"},
        }
    )
    diags = diagnose_markdown_links(ws, ["mentions"])
    assert diags == [
        MarkdownLinkDiagnostic(
            "missing_leading_slash",
            "business/landscape.md",
            "mentions",
            "competition/reports/foo.md",
            (),
            "competition/reports/foo.md",
        )
    ]


def test_classify_missing_leading_slash_does_not_fire_when_workspace_rooted_also_misses(
    make_workspace,
):
    # Genuine miss — neither source-relative nor workspace-rooted resolves.
    # Must classify as `unresolved`, not `missing_leading_slash` (which would
    # offer a bogus suggestion).
    ws = make_workspace(
        {
            "business/landscape.md": {
                "frontmatter": None,
                "body": "[r](competition/reports/foo.md)\n",
            },
        }
    )
    diags = diagnose_markdown_links(ws, ["mentions"])
    assert diags == [
        MarkdownLinkDiagnostic(
            "unresolved",
            "business/landscape.md",
            "mentions",
            "competition/reports/foo.md",
            (),
            None,
        )
    ]


def test_classify_outside_workspace_for_leading_slash_system_path(make_workspace):
    ws = make_workspace(
        {
            "notes/source.md": {
                "frontmatter": None,
                "body": "[r](/Users/me/external.md)\n",
            },
        }
    )
    diags = diagnose_markdown_links(ws, ["mentions"])
    assert diags == [
        MarkdownLinkDiagnostic(
            "outside_workspace",
            "notes/source.md",
            "mentions",
            "/Users/me/external.md",
            (),
            None,
        )
    ]


def test_classify_outside_workspace_for_raw_system_path_shape(make_workspace):
    # No leading slash, but the raw first segment is system-absolute-ish and
    # no workspace packet shadows it. Source-relative resolution produces
    # `notes/Users/me/external.md` (miss); classifier looks at the raw
    # first segment to fire the kind.
    ws = make_workspace(
        {
            "notes/source.md": {
                "frontmatter": None,
                "body": "[r](Users/me/external.md)\n",
            },
        }
    )
    diags = diagnose_markdown_links(ws, ["mentions"])
    assert diags == [
        MarkdownLinkDiagnostic(
            "outside_workspace",
            "notes/source.md",
            "mentions",
            "Users/me/external.md",
            (),
            None,
        )
    ]


def test_classify_outside_workspace_shadow_exception(make_workspace):
    # Workspace has a legitimate `Users/profile.md` top-level — `Users` is
    # not a system-absolute path from this workspace's perspective. The
    # heuristic falls through to `unresolved`.
    ws = make_workspace(
        {
            "Users/profile.md": {"frontmatter": None, "body": "profile\n"},
            "notes/source.md": {
                "frontmatter": None,
                "body": "[r](Users/me/external.md)\n",
            },
        }
    )
    diags = diagnose_markdown_links(ws, ["mentions"])
    assert diags == [
        MarkdownLinkDiagnostic(
            "unresolved",
            "notes/source.md",
            "mentions",
            "Users/me/external.md",
            (),
            None,
        )
    ]


# ---------------------------------------------------------------------------
# Warning-format pins — exact key phrase per kind, source + raw substring
# present so users can grep their source files.
# ---------------------------------------------------------------------------


def test_format_warning_above_root():
    d = MarkdownLinkDiagnostic(
        "above_root", "notes/deep/source.md", "mentions", "../../../outside.md", ()
    )
    text = format_markdown_link_warning(d)
    assert "walks above workspace root" in text
    assert "../../../outside.md" in text
    assert "notes/deep/source.md" in text


def test_format_warning_outside_workspace():
    d = MarkdownLinkDiagnostic(
        "outside_workspace", "notes/source.md", "mentions", "/Users/me/external.md", ()
    )
    text = format_markdown_link_warning(d)
    assert "points outside workspace" in text
    assert "/Users/me/external.md" in text
    assert "notes/source.md" in text


def test_format_warning_missing_leading_slash():
    d = MarkdownLinkDiagnostic(
        "missing_leading_slash",
        "business/landscape.md",
        "mentions",
        "competition/reports/foo.md",
        (),
        "competition/reports/foo.md",
    )
    text = format_markdown_link_warning(d)
    assert "did you mean [...](/competition/reports/foo.md)?" in text
    assert "leading slash anchors at workspace root" in text
    assert "business/landscape.md" in text
