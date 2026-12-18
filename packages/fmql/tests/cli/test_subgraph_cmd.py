from __future__ import annotations

import json
from pathlib import Path

from typer.testing import CliRunner

from fmql.cli.main import app


def test_subgraph_forward_single_hop(tmp_path: Path, write_blocked_ws):
    write_blocked_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "subgraph",
            'MATCH (t) WHERE t.uuid = "c" RETURN t',
            "-w",
            str(tmp_path),
            "--follow",
            "blocked_by",
            "--direction",
            "reverse",
            "--depth",
            "1",
            "--resolver",
            "uuid",
        ],
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout.strip())
    assert sorted(n["id"] for n in payload["nodes"]) == ["c.md"]
    assert payload["edges"] == []


def test_subgraph_forward_depth_star_full_closure(tmp_path: Path, write_blocked_ws):
    write_blocked_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "subgraph",
            'MATCH (t) WHERE t.uuid = "c" RETURN t',
            "-w",
            str(tmp_path),
            "--follow",
            "blocked_by",
            "--resolver",
            "uuid",
        ],
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout.strip())
    ids = sorted(n["id"] for n in payload["nodes"])
    assert ids == ["a.md", "b.md", "c.md"]
    edges = [(e["source"], e["target"], e["field"]) for e in payload["edges"]]
    assert ("c.md", "b.md", "blocked_by") in edges
    assert ("b.md", "a.md", "blocked_by") in edges


def test_subgraph_reverse_direction(tmp_path: Path, write_blocked_ws):
    write_blocked_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "subgraph",
            'MATCH (t) WHERE t.uuid = "a" RETURN t',
            "-w",
            str(tmp_path),
            "--follow",
            "blocked_by",
            "--direction",
            "reverse",
            "--resolver",
            "uuid",
        ],
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout.strip())
    ids = sorted(n["id"] for n in payload["nodes"])
    assert ids == ["a.md", "b.md", "c.md"]
    edges = [(e["source"], e["target"], e["field"]) for e in payload["edges"]]
    assert ("b.md", "a.md", "blocked_by") in edges
    assert ("c.md", "b.md", "blocked_by") in edges


def test_subgraph_ids_only(tmp_path: Path, write_blocked_ws):
    write_blocked_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "subgraph",
            'MATCH (t) WHERE t.uuid = "c" RETURN t',
            "-w",
            str(tmp_path),
            "--follow",
            "blocked_by",
            "--resolver",
            "uuid",
            "--ids-only",
        ],
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout.strip())
    for node in payload["nodes"]:
        assert set(node.keys()) == {"id"}


def test_subgraph_no_include_origin(tmp_path: Path, write_blocked_ws):
    write_blocked_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "subgraph",
            'MATCH (t) WHERE t.uuid = "c" RETURN t',
            "-w",
            str(tmp_path),
            "--follow",
            "blocked_by",
            "--resolver",
            "uuid",
            "--no-include-origin",
        ],
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout.strip())
    ids = sorted(n["id"] for n in payload["nodes"])
    assert ids == ["a.md", "b.md"]


def test_subgraph_resolver_mismatch_emits_warning(tmp_path: Path, write_blocked_ws):
    write_blocked_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "subgraph",
            'MATCH (t) WHERE t.uuid = "c" RETURN t',
            "-w",
            str(tmp_path),
            "--follow",
            "blocked_by",
        ],
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout.strip())
    assert payload["edges"] == []
    assert "warning:" in result.stderr
    assert "blocked_by" in result.stderr
    assert "observed as" in result.stderr


def test_subgraph_warning_fires_on_partial_mismatch_with_nonempty_edges(tmp_path: Path):
    root = tmp_path
    root.mkdir(parents=True, exist_ok=True)
    (root / "a.md").write_text("---\nuuid: a\n---\n", encoding="utf-8")
    (root / "b.md").write_text("---\nuuid: b\nblocked_by: [a, ghost]\n---\n", encoding="utf-8")
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "subgraph",
            'MATCH (t) WHERE t.uuid = "b" RETURN t',
            "-w",
            str(tmp_path),
            "--follow",
            "blocked_by",
            "--resolver",
            "uuid",
        ],
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout.strip())
    assert len(payload["edges"]) == 1
    assert "warning:" in result.stderr


def test_subgraph_invalid_depth_exits_2(tmp_path: Path, write_blocked_ws):
    write_blocked_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "subgraph",
            'MATCH (t) WHERE t.uuid = "c" RETURN t',
            "-w",
            str(tmp_path),
            "--follow",
            "blocked_by",
            "--depth",
            "foo",
            "--resolver",
            "uuid",
        ],
    )
    assert result.exit_code == 2


def test_subgraph_format_cytoscape(tmp_path: Path, write_blocked_ws):
    write_blocked_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "subgraph",
            'MATCH (t) WHERE t.uuid = "c" RETURN t',
            "-w",
            str(tmp_path),
            "--follow",
            "blocked_by",
            "--resolver",
            "uuid",
            "--format",
            "cytoscape",
        ],
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout.strip())
    assert set(payload.keys()) == {"elements"}
    assert set(payload["elements"].keys()) == {"nodes", "edges"}
    node_ids = sorted(n["data"]["id"] for n in payload["elements"]["nodes"])
    assert node_ids == ["a.md", "b.md", "c.md"]
    edge_ids = {e["data"]["id"] for e in payload["elements"]["edges"]}
    assert "c.md__blocked_by__b.md" in edge_ids
    assert "b.md__blocked_by__a.md" in edge_ids
    for n in payload["elements"]["nodes"]:
        assert "frontmatter" in n["data"]


def test_subgraph_format_cytoscape_ids_only(tmp_path: Path, write_blocked_ws):
    write_blocked_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "subgraph",
            'MATCH (t) WHERE t.uuid = "c" RETURN t',
            "-w",
            str(tmp_path),
            "--follow",
            "blocked_by",
            "--resolver",
            "uuid",
            "--format",
            "cytoscape",
            "--ids-only",
        ],
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout.strip())
    for n in payload["elements"]["nodes"]:
        assert set(n["data"].keys()) == {"id"}


def test_subgraph_format_raw_matches_default(tmp_path: Path, write_blocked_ws):
    write_blocked_ws(tmp_path)
    runner = CliRunner()
    args = [
        "subgraph",
        'MATCH (t) WHERE t.uuid = "c" RETURN t',
        "-w",
        str(tmp_path),
        "--follow",
        "blocked_by",
        "--resolver",
        "uuid",
    ]
    default_result = runner.invoke(app, args)
    raw_result = runner.invoke(app, [*args, "--format", "raw"])
    assert default_result.exit_code == 0
    assert raw_result.exit_code == 0
    assert json.loads(default_result.stdout) == json.loads(raw_result.stdout)


def test_subgraph_format_unknown_exits_2(tmp_path: Path, write_blocked_ws):
    write_blocked_ws(tmp_path)
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "subgraph",
            'MATCH (t) WHERE t.uuid = "c" RETURN t',
            "-w",
            str(tmp_path),
            "--follow",
            "blocked_by",
            "--resolver",
            "uuid",
            "--format",
            "graphviz",
        ],
    )
    assert result.exit_code == 2


def test_subgraph_projection_seed_error_names_fmql_query(tmp_path: Path, write_blocked_ws):
    write_blocked_ws(tmp_path)
    result = CliRunner().invoke(
        app,
        ["subgraph", "MATCH (t) RETURN t.uuid", "-w", str(tmp_path), "--follow", "blocked_by"],
    )
    assert result.exit_code == 2
    assert "the `fmql query` CLI" in result.output
    assert "fmql cypher" not in result.output


def test_subgraph_follow_twice_returns_the_edges_of_both_fields(tmp_path: Path):
    (tmp_path / "a.md").write_text(
        "---\nuuid: a\nblocked_by: b\nparent: c\n---\n", encoding="utf-8"
    )
    (tmp_path / "b.md").write_text("---\nuuid: b\nparent: c\n---\n", encoding="utf-8")
    (tmp_path / "c.md").write_text("---\nuuid: c\n---\n", encoding="utf-8")
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "subgraph",
            'MATCH (t) WHERE t.uuid = "a" RETURN t',
            "-w",
            str(tmp_path),
            "--follow",
            "blocked_by",
            "--follow",
            "parent",
            "--resolver",
            "uuid",
            "--ids-only",
        ],
    )
    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout.strip())
    assert sorted(n["id"] for n in payload["nodes"]) == ["a.md", "b.md", "c.md"]
    assert sorted((e["source"], e["target"], e["field"]) for e in payload["edges"]) == [
        ("a.md", "b.md", "blocked_by"),
        ("a.md", "c.md", "parent"),
        ("b.md", "c.md", "parent"),
    ]


def _subgraph_ids(root: Path, query: str, *args: str) -> dict:
    result = CliRunner().invoke(
        app, ["subgraph", query, "-w", str(root), "--ids-only", *args], catch_exceptions=False
    )
    assert result.exit_code == 0, result.output
    return json.loads(result.stdout)


# `--resolver` on subgraph is the resolver of the `--follow` walk: it wins over
# the field's binding in WORKSPACE.md (parent: uuid finds a.md, slug c.md).
def test_subgraph_resolver_wins_over_workspace_md_binding_in_the_walk(
    tmp_path: Path, write_parent_bound_ws
):
    write_parent_bound_ws(tmp_path)
    out = _subgraph_ids(
        tmp_path,
        'MATCH (t) WHERE t.parent = "shared" RETURN t',
        "--follow",
        "parent",
        "--resolver",
        "slug",
    )
    assert out["edges"] == [{"source": "b.md", "target": "c.md", "field": "parent"}]


# A MATCH relation in subgraph's query goes by the binding, never by --resolver.
def test_subgraph_resolver_does_not_reach_a_match_relation(tmp_path: Path, write_parent_bound_ws):
    write_parent_bound_ws(tmp_path)
    out = _subgraph_ids(
        tmp_path,
        "MATCH (b)-[:parent]->(p) RETURN p",
        "--follow",
        "parent",
        "--resolver",
        "slug",
    )
    assert out["nodes"] == [{"id": "a.md"}]
    assert out["edges"] == []


# With no binding for `parent`, a MATCH relation falls back to `path`, which
# finds no `shared.md`, so nothing is seeded; were --resolver its default, slug
# would seed c.md.
def test_subgraph_resolver_is_not_a_match_default(tmp_path: Path):
    (tmp_path / "b.md").write_text("---\nparent: shared\n---\n", encoding="utf-8")
    (tmp_path / "c.md").write_text("---\nslug: shared\n---\n", encoding="utf-8")
    out = _subgraph_ids(
        tmp_path,
        "MATCH (a)-[:parent]->(b) RETURN b",
        "--follow",
        "parent",
        "--resolver",
        "slug",
    )
    assert out == {"nodes": [], "edges": []}
