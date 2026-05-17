from __future__ import annotations

from fmql.cypher import compile_cypher
from fmql.resolvers import RelativePathResolver, UuidResolver
from fmql.traversal import follow


def test_follow_mentions_from_body_includes_markdown_links(obsidian_vault_ws):
    # MdLinks.md body: simple/extensionless/fragment/query → Strategy.md (deduped),
    # percent-encoded → My Note.md; external / anchor / image / dangling all
    # drop with no edge. Strategy ambiguity (two Strategy packets) resolves to
    # the top-level one via path-form direct lookup.
    result = follow(obsidian_vault_ws, ["MdLinks.md"], field="mentions", depth=1)
    assert result == ["My Note.md", "Strategy.md"]


def test_follow_mentions_dedup_across_syntaxes(obsidian_vault_ws):
    # MdMixedRef.md body has [[Notebook]] AND [nb](Notebook.md). Per ADR 0014
    # they fuse into one `mentions` edge.
    result = follow(obsidian_vault_ws, ["MdMixedRef.md"], field="mentions", depth=1)
    assert result == ["Notebook.md"]


def test_follow_mentions_distinct_across_targets(make_workspace):
    # Different syntaxes pointing at different targets stay as two edges.
    ws = make_workspace(
        {
            "A.md": {"frontmatter": None, "body": "a\n"},
            "B.md": {"frontmatter": None, "body": "b\n"},
            "Hub.md": {"frontmatter": None, "body": "wiki [[A]]; md [b](B.md)\n"},
        }
    )
    result = follow(ws, ["Hub.md"], field="mentions", depth=1)
    assert result == ["A.md", "B.md"]


def test_dangling_markdown_link_yields_no_edge(obsidian_vault_ws):
    # MdLinks.md has [missing](DoesNotExist.md); silently dropped.
    result = follow(obsidian_vault_ws, ["MdLinks.md"], field="mentions", depth=1)
    assert "DoesNotExist.md" not in result
    assert "DoesNotExist" not in result


def test_external_url_yields_no_edge(make_workspace):
    ws = make_workspace(
        {
            "Hub.md": {"frontmatter": None, "body": "[anthropic](https://anthropic.com)\n"},
        }
    )
    assert follow(ws, ["Hub.md"], field="mentions", depth=1) == []


def test_image_syntax_yields_no_edge(make_workspace):
    ws = make_workspace(
        {
            "Image.md": {"frontmatter": None, "body": "img\n"},
            "Hub.md": {"frontmatter": None, "body": "![alt](Image.md)\n"},
        }
    )
    assert follow(ws, ["Hub.md"], field="mentions", depth=1) == []


def test_anchor_only_yields_no_edge(make_workspace):
    ws = make_workspace({"Hub.md": {"frontmatter": None, "body": "[top](#heading)\n"}})
    assert follow(ws, ["Hub.md"], field="mentions", depth=1) == []


def test_follow_mentions_source_relative_from_nested_dir(make_workspace):
    # Nested source linking by relative path — ADR 0015 source-relative rule.
    # `[r](agents/researcher.md)` from `business/competition/WORKSPACE.md`
    # resolves to `business/competition/agents/researcher.md`.
    ws = make_workspace(
        {
            "business/competition/WORKSPACE.md": {
                "frontmatter": None,
                "body": "see [r](agents/researcher.md)\n",
            },
            "business/competition/agents/researcher.md": {
                "frontmatter": None,
                "body": "r\n",
            },
        }
    )
    result = follow(ws, ["business/competition/WORKSPACE.md"], field="mentions", depth=1)
    assert result == ["business/competition/agents/researcher.md"]


def test_follow_mentions_source_relative_dotdot(make_workspace):
    # `../../notes/x.md` walks up two levels from the source's parent.
    ws = make_workspace(
        {
            "business/notes/strategy.md": {"frontmatter": None, "body": "s\n"},
            "business/competition/reports/openai.md": {
                "frontmatter": None,
                "body": "context: [s](../../notes/strategy.md)\n",
            },
        }
    )
    result = follow(ws, ["business/competition/reports/openai.md"], field="mentions", depth=1)
    assert result == ["business/notes/strategy.md"]


def test_follow_mentions_leading_slash_workspace_rooted(make_workspace):
    # Leading `/` flips to workspace-root anchoring even from a nested source.
    ws = make_workspace(
        {
            "TopLevel.md": {"frontmatter": None, "body": "t\n"},
            "deep/nested/Hub.md": {
                "frontmatter": None,
                "body": "root: [t](/TopLevel.md)\n",
            },
        }
    )
    result = follow(ws, ["deep/nested/Hub.md"], field="mentions", depth=1)
    assert result == ["TopLevel.md"]


def test_follow_mentions_reverse_includes_markdown_link_sources(obsidian_vault_ws):
    # Strategy.md is referenced by Index.md (wikilink) and MdLinks.md (markdown
    # link); both contribute to reverse mentions adjacency under the union.
    result = follow(
        obsidian_vault_ws,
        ["Strategy.md"],
        field="mentions",
        depth=1,
        direction="reverse",
    )
    assert "Index.md" in result
    assert "MdLinks.md" in result


def test_frontmatter_scalar_markdown_link_typed_by_property(obsidian_vault_ws):
    # MdScalarRef.md frontmatter `canonical: "[strategy](Strategy.md)"` →
    # edge of type `canonical` to Strategy.md.
    result = follow(obsidian_vault_ws, ["MdScalarRef.md"], field="canonical", depth=1)
    assert result == ["Strategy.md"]


def test_frontmatter_list_with_markdown_link_typed_by_property(obsidian_vault_ws):
    # MdListRef.md related: ["[[Playbook]]", "[strategy](Strategy.md)", "extra.md"]
    # — wikilink + markdown-link + resolver-bare-string all produce edges.
    result = follow(
        obsidian_vault_ws,
        ["MdListRef.md"],
        field="related",
        depth=1,
        resolver=RelativePathResolver(),
    )
    assert result == ["Playbook.md", "Strategy.md", "extra.md"]


def test_mixed_list_resolver_does_not_run_for_markdown_link_item(obsidian_vault_ws):
    # Pinning the "[label](path) wins, resolver doesn't run for that item" rule
    # — symmetric to the wikilink shadowing test. UuidResolver would NOT match
    # "[strategy](Strategy.md)" as a string, but the markdown-link path
    # bypasses it entirely.
    result = follow(
        obsidian_vault_ws,
        ["MdListRef.md"],
        field="related",
        depth=1,
        resolver=UuidResolver(),
    )
    # Only the wikilink and markdown-link items produce edges; "extra.md"
    # bare string is unmatched by UuidResolver and dropped.
    assert result == ["Playbook.md", "Strategy.md"]


def test_cypher_match_mentions_includes_markdown_links(obsidian_vault_ws):
    result = compile_cypher(
        'MATCH (a)-[:mentions]->(b) WHERE a._id = "MdLinks.md" RETURN b',
        obsidian_vault_ws,
    )
    targets = sorted(row[0] for row in result.rows)
    assert targets == ["My Note.md", "Strategy.md"]


def test_cypher_match_property_name_for_markdown_link(obsidian_vault_ws):
    result = compile_cypher(
        "MATCH (a)-[:canonical]->(b) RETURN a, b",
        obsidian_vault_ws,
    )
    rows = sorted((row[0], row[1]) for row in result.rows)
    assert rows == [("MdScalarRef.md", "Strategy.md")]


def test_mentions_union_in_cypher_for_mixed_ref(obsidian_vault_ws):
    # Same target via two syntaxes → one row, not two.
    result = compile_cypher(
        'MATCH (a)-[:mentions]->(b) WHERE a._id = "MdMixedRef.md" RETURN b',
        obsidian_vault_ws,
    )
    assert [row[0] for row in result.rows] == ["Notebook.md"]
