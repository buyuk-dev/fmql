from __future__ import annotations

import pytest

from fmql.markdown_links import (
    MarkdownLinkResolution,
    MarkdownLinkTarget,
    match_whole_value_markdown_link,
    parse_body_markdown_links,
    resolve_markdown_link,
)

# ---- body parsing ----


def test_parse_single_body_markdown_link():
    links = parse_body_markdown_links("see [strategy](Strategy.md) for details")
    assert links == [MarkdownLinkTarget(raw="Strategy.md", target="Strategy.md")]


def test_parse_multiple_body_markdown_links():
    body = "see [a](A.md) then [b](B.md) and [c](C.md)"
    targets = [link.target for link in parse_body_markdown_links(body)]
    assert targets == ["A.md", "B.md", "C.md"]


def test_parse_ignores_image_syntax():
    # Negative lookbehind on `!` keeps image links out.
    assert parse_body_markdown_links("inline: ![diagram](image.png)") == []


def test_parse_extensionless_appends_md():
    [link] = parse_body_markdown_links("see [note](Notebook)")
    assert link.target == "Notebook.md"


def test_parse_non_md_extension_left_alone():
    # Non-markdown attachments (PDFs, scripts, images) keep their extension
    # rather than getting mangled into `.pdf.md` / `.py.md`. They won't
    # resolve (fmql indexes `.md` only), but the dangling diagnostic shows
    # the path the user actually wrote.
    [link] = parse_body_markdown_links("see [profile](Michal.pdf)")
    assert link.target == "Michal.pdf"
    [link] = parse_body_markdown_links("see [script](runtime.py)")
    assert link.target == "runtime.py"
    [link] = parse_body_markdown_links("see [img](diagram.svg)")
    assert link.target == "diagram.svg"


def test_parse_extension_in_nested_path():
    # Extension detection looks at the last segment only — a `.` in an
    # intermediate directory doesn't suppress the `.md` append.
    [link] = parse_body_markdown_links("see [n](path.with.dots/Note)")
    assert link.target == "path.with.dots/Note.md"


def test_parse_percent_encoded_path_decoded():
    [link] = parse_body_markdown_links("see [note](My%20Note.md)")
    assert link.raw == "My%20Note.md"
    assert link.target == "My Note.md"


def test_parse_strips_fragment():
    [link] = parse_body_markdown_links("see [s](Note.md#section)")
    assert link.target == "Note.md"


def test_parse_strips_query():
    [link] = parse_body_markdown_links("see [s](Note.md?x=1)")
    assert link.target == "Note.md"


@pytest.mark.parametrize(
    "url",
    ["http://example.com", "https://example.com", "ftp://example.com"],
)
def test_parse_excludes_external_urls(url):
    assert parse_body_markdown_links(f"[a]({url})") == []


def test_parse_excludes_anchor_only():
    assert parse_body_markdown_links("[top](#heading)") == []


def test_parse_excludes_empty_target():
    assert parse_body_markdown_links("[empty]()") == []


def test_parse_excludes_whitespace_only_target():
    assert parse_body_markdown_links("[ws](   )") == []


def test_parse_path_form_preserves_slash():
    [link] = parse_body_markdown_links("see [r](folder/Note.md)")
    assert link.target == "folder/Note.md"


def test_parse_path_form_appends_md_with_slash():
    [link] = parse_body_markdown_links("see [r](folder/Note)")
    assert link.target == "folder/Note.md"


def test_parse_fragment_and_query_combined():
    # Fragment splits first; query inside fragment stays as part of fragment-discarded.
    [link] = parse_body_markdown_links("see [s](Note.md?x=1#section)")
    assert link.target == "Note.md"


# ---- whole-value matching ----


def test_match_whole_value_scalar():
    assert match_whole_value_markdown_link("[s](Note.md)") == MarkdownLinkTarget(
        raw="Note.md", target="Note.md"
    )


def test_match_whole_value_with_surrounding_whitespace():
    assert match_whole_value_markdown_link("  [s](Note.md)\n") == MarkdownLinkTarget(
        raw="Note.md", target="Note.md"
    )


def test_match_whole_value_rejects_partial():
    assert match_whole_value_markdown_link("prefix [s](Note.md) suffix") is None


def test_match_whole_value_rejects_non_string():
    assert match_whole_value_markdown_link(None) is None
    assert match_whole_value_markdown_link(42) is None
    assert match_whole_value_markdown_link(["[s](Note.md)"]) is None


def test_match_whole_value_rejects_image_syntax():
    # Whole-value regex doesn't carry a lookbehind, but ! before `[` makes the
    # match start at `[` mid-string, which fails the `^\s*` anchor.
    assert match_whole_value_markdown_link("![diagram](image.png)") is None


def test_match_whole_value_excludes_external():
    # Pattern matches structurally, but `_normalize_target` drops `://`.
    assert match_whole_value_markdown_link("[a](https://example.com)") is None


def test_match_whole_value_excludes_anchor_only():
    assert match_whole_value_markdown_link("[top](#heading)") is None


def test_match_whole_value_percent_encoded():
    target = match_whole_value_markdown_link("[note](My%20Note.md)")
    assert target == MarkdownLinkTarget(raw="My%20Note.md", target="My Note.md")


# ---- resolution ----


def test_resolve_path_form_with_md(make_workspace):
    ws = make_workspace({"Strategy.md": {"frontmatter": None, "body": "s\n"}})
    link = MarkdownLinkTarget(raw="Strategy.md", target="Strategy.md")
    res = resolve_markdown_link(link, ws, "Source.md")
    assert res == MarkdownLinkResolution(target="Strategy.md", candidates=("Strategy.md",))


def test_resolve_missing_returns_empty(make_workspace):
    ws = make_workspace({"Other.md": {"frontmatter": None, "body": "o\n"}})
    link = MarkdownLinkTarget(raw="Missing.md", target="Missing.md")
    res = resolve_markdown_link(link, ws, "Source.md")
    assert res == MarkdownLinkResolution(target=None, candidates=())


def test_resolve_nested_path(make_workspace):
    # Source at workspace root resolving `folder/Note.md` is the same under
    # both rules — pinning that source-relative resolution from the root is
    # the equivalent of workspace-rooted lookup.
    ws = make_workspace(
        {
            "folder/Note.md": {"frontmatter": None, "body": "n\n"},
            "OtherNote.md": {"frontmatter": None, "body": "o\n"},
        }
    )
    link = MarkdownLinkTarget(raw="folder/Note.md", target="folder/Note.md")
    res = resolve_markdown_link(link, ws, "OtherNote.md")
    assert res.target == "folder/Note.md"


def test_resolve_percent_decoded_path(make_workspace):
    # Parser already normalized "My%20Note.md" → "My Note.md"; resolver looks
    # up the decoded form.
    ws = make_workspace({"My Note.md": {"frontmatter": None, "body": "n\n"}})
    link = MarkdownLinkTarget(raw="My%20Note.md", target="My Note.md")
    res = resolve_markdown_link(link, ws, "Source.md")
    assert res.target == "My Note.md"


def test_resolve_does_not_fall_back_to_basename(make_workspace):
    # Wikilinks default to basename-stem lookup; markdown links don't.
    # `[s](Strategy)` is normalized to `Strategy.md` which IS a direct path
    # lookup — there's no separate stem fallback. The pin here: a packet at
    # `nested/Strategy.md` is NOT reachable from `[s](Strategy)` (source at
    # root resolves to `Strategy.md` at root, which doesn't exist).
    ws = make_workspace({"nested/Strategy.md": {"frontmatter": None, "body": "s\n"}})
    link = MarkdownLinkTarget(raw="Strategy", target="Strategy.md")
    res = resolve_markdown_link(link, ws, "Source.md")
    assert res.target is None


# ---- ADR 0015: source-relative resolution ----


def test_resolve_source_relative_sibling(make_workspace):
    # Source in subdir links to a sibling — workspace-rooted lookup of the
    # bare target would fail; source-relative succeeds.
    ws = make_workspace(
        {
            "competition/WORKSPACE.md": {"frontmatter": None, "body": "ws\n"},
            "competition/agents/researcher.md": {"frontmatter": None, "body": "r\n"},
        }
    )
    link = MarkdownLinkTarget(raw="agents/researcher.md", target="agents/researcher.md")
    res = resolve_markdown_link(link, ws, "competition/WORKSPACE.md")
    assert res.target == "competition/agents/researcher.md"


def test_resolve_source_relative_dotdot(make_workspace):
    # `../../notes/x.md` from a nested file resolves by walking up two levels.
    ws = make_workspace(
        {
            "business/notes/strategy.md": {"frontmatter": None, "body": "s\n"},
            "business/competition/reports/openai.md": {"frontmatter": None, "body": "o\n"},
        }
    )
    link = MarkdownLinkTarget(raw="../../notes/strategy.md", target="../../notes/strategy.md")
    res = resolve_markdown_link(link, ws, "business/competition/reports/openai.md")
    assert res.target == "business/notes/strategy.md"


def test_resolve_source_relative_dot_slash(make_workspace):
    # `./Note.md` is equivalent to `Note.md` — explicit current-directory.
    ws = make_workspace(
        {
            "folder/Hub.md": {"frontmatter": None, "body": "h\n"},
            "folder/Note.md": {"frontmatter": None, "body": "n\n"},
        }
    )
    link = MarkdownLinkTarget(raw="./Note.md", target="./Note.md")
    res = resolve_markdown_link(link, ws, "folder/Hub.md")
    assert res.target == "folder/Note.md"


def test_resolve_leading_slash_workspace_rooted(make_workspace):
    # Leading `/` flips back to workspace-root anchoring regardless of source.
    ws = make_workspace(
        {
            "folder/Hub.md": {"frontmatter": None, "body": "h\n"},
            "TopLevel.md": {"frontmatter": None, "body": "t\n"},
        }
    )
    link = MarkdownLinkTarget(raw="/TopLevel.md", target="/TopLevel.md")
    res = resolve_markdown_link(link, ws, "folder/Hub.md")
    assert res.target == "TopLevel.md"


def test_resolve_walks_above_workspace_root_returns_none(make_workspace):
    # `..` from a root-level source pops past the workspace root — no resolution.
    ws = make_workspace({"Hub.md": {"frontmatter": None, "body": "h\n"}})
    link = MarkdownLinkTarget(raw="../Outside.md", target="../Outside.md")
    res = resolve_markdown_link(link, ws, "Hub.md")
    assert res.target is None
    assert res.candidates == ()


def test_resolve_workspace_rooted_target_is_not_source_relative(make_workspace):
    # Pin: a bare target (no leading `/`) is *not* interpreted as workspace-
    # rooted when the source is in a subdirectory. `[x](agents/researcher.md)`
    # from `business/WORKSPACE.md` does NOT find a top-level `agents/researcher.md`.
    ws = make_workspace(
        {
            "business/WORKSPACE.md": {"frontmatter": None, "body": "w\n"},
            "agents/researcher.md": {"frontmatter": None, "body": "r\n"},
        }
    )
    link = MarkdownLinkTarget(raw="agents/researcher.md", target="agents/researcher.md")
    res = resolve_markdown_link(link, ws, "business/WORKSPACE.md")
    assert res.target is None
