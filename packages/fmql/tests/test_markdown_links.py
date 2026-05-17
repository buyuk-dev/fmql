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
    res = resolve_markdown_link(link, ws)
    assert res == MarkdownLinkResolution(target="Strategy.md", candidates=("Strategy.md",))


def test_resolve_missing_returns_empty(make_workspace):
    ws = make_workspace({"Other.md": {"frontmatter": None, "body": "o\n"}})
    link = MarkdownLinkTarget(raw="Missing.md", target="Missing.md")
    res = resolve_markdown_link(link, ws)
    assert res == MarkdownLinkResolution(target=None, candidates=())


def test_resolve_nested_path(make_workspace):
    ws = make_workspace(
        {
            "folder/Note.md": {"frontmatter": None, "body": "n\n"},
            "OtherNote.md": {"frontmatter": None, "body": "o\n"},
        }
    )
    link = MarkdownLinkTarget(raw="folder/Note.md", target="folder/Note.md")
    res = resolve_markdown_link(link, ws)
    assert res.target == "folder/Note.md"


def test_resolve_percent_decoded_path(make_workspace):
    # Parser already normalized "My%20Note.md" → "My Note.md"; resolver looks
    # up the decoded form.
    ws = make_workspace({"My Note.md": {"frontmatter": None, "body": "n\n"}})
    link = MarkdownLinkTarget(raw="My%20Note.md", target="My Note.md")
    res = resolve_markdown_link(link, ws)
    assert res.target == "My Note.md"


def test_resolve_does_not_fall_back_to_basename(make_workspace):
    # Wikilinks default to basename-stem lookup; markdown links don't.
    # `[s](Strategy)` is normalized to `Strategy.md` which IS a direct path
    # lookup — there's no separate stem fallback. The pin here: a packet at
    # `nested/Strategy.md` is NOT reachable from `[s](Strategy)`.
    ws = make_workspace({"nested/Strategy.md": {"frontmatter": None, "body": "s\n"}})
    link = MarkdownLinkTarget(raw="Strategy", target="Strategy.md")
    res = resolve_markdown_link(link, ws)
    assert res.target is None
