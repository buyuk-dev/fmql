from __future__ import annotations

import pytest

from fmql.cypher.compile import parse_cypher
from fmql.cypher.executor import compile_cypher_ast
from fmql.edits import EditPlan
from fmql.errors import CypherError


@pytest.fixture
def status_ws(make_workspace):
    spec = {
        "tasks/a.md": {"frontmatter": {"uuid": "a", "status": "old"}, "body": "a\n"},
        "tasks/b.md": {"frontmatter": {"uuid": "b", "status": "old"}, "body": "b\n"},
        "tasks/c.md": {"frontmatter": {"uuid": "c", "status": "new"}, "body": "c\n"},
    }
    return make_workspace(spec)


@pytest.fixture
def id_refs_ws(make_workspace):
    spec = {
        "tasks/a.md": {"frontmatter": {"id": 1, "slug": "alpha"}, "body": "a\n"},
        "tasks/b.md": {"frontmatter": {"id": 8, "slug": "bravo"}, "body": "b\n"},
        "tasks/c.md": {
            "frontmatter": {"id": 17, "slug": "charlie", "depends_on": [1, 8]},
            "body": "c\n",
        },
    }
    ws = make_workspace(spec)
    from fmql.resolvers import IdResolver

    ws.resolvers["depends_on"] = IdResolver()
    return ws


def test_set_literal_produces_plan(status_ws):
    ast = parse_cypher('MATCH (t) WHERE t.status = "old" SET t.status = "archived"')
    execution = compile_cypher_ast(ast, status_ws)
    assert execution.plan is not None
    assert execution.result is None
    assert {op.packet_id for op in execution.plan.ops} == {"tasks/a.md", "tasks/b.md"}


def test_set_apply_writes_files(status_ws):
    ast = parse_cypher('MATCH (t) WHERE t.status = "old" SET t.status = "archived"')
    execution = compile_cypher_ast(ast, status_ws)
    report = execution.plan.apply(confirm=False)
    assert sorted(report.written) == ["tasks/a.md", "tasks/b.md"]
    a = status_ws.packets["tasks/a.md"].as_plain()
    assert a["status"] == "archived"
    c = status_ws.packets["tasks/c.md"].as_plain()
    assert c["status"] == "new"


def test_set_with_function_call_migrates_ids_to_slugs(id_refs_ws):
    ast = parse_cypher('MATCH (t) SET t.depends_on = field(resolve(t.depends_on, "id"), "slug")')
    execution = compile_cypher_ast(ast, id_refs_ws)
    report = execution.plan.apply(confirm=False)
    assert "tasks/c.md" in report.written
    c = id_refs_ws.packets["tasks/c.md"].as_plain()
    assert list(c["depends_on"]) == ["alpha", "bravo"]


def test_set_with_return_shows_values_after_the_write(status_ws):
    ast = parse_cypher(
        'MATCH (t) WHERE t.status = "old" SET t.status = "archived" RETURN t, t.status'
    )
    execution = compile_cypher_ast(ast, status_ws)
    assert execution.plan is not None
    assert execution.result is not None
    rows = {row[0]: row[1] for row in execution.result.rows}
    assert rows == {"tasks/a.md": "archived", "tasks/b.md": "archived"}
    # Nothing is written yet: the values come from the plan, not from the files.
    assert status_ws.packets["tasks/a.md"].as_plain()["status"] == "old"


def test_set_without_return_does_not_compute_the_frontmatter_after_the_write(
    status_ws, monkeypatch
):
    def fail(self):
        raise AssertionError("edited_frontmatter() called with nothing to read it")

    monkeypatch.setattr(EditPlan, "edited_frontmatter", fail)
    ast = parse_cypher('MATCH (t) WHERE t.status = "old" SET t.status = "archived"')
    execution = compile_cypher_ast(ast, status_ws)
    assert execution.plan is not None
    assert execution.frontmatter == {}


def test_set_with_return_matches_the_frontmatter_the_write_gives(status_ws):
    ast = parse_cypher('MATCH (t) WHERE t.status = "old" SET t.status = "archived" RETURN t')
    execution = compile_cypher_ast(ast, status_ws)
    assert execution.plan is not None
    execution.plan.apply(confirm=False)
    for pid, frontmatter in execution.frontmatter.items():
        assert frontmatter == status_ws.packets[pid].as_plain()
    assert execution.frontmatter["tasks/a.md"]["status"] == "archived"


def test_remove_with_return_shows_the_field_gone(status_ws):
    ast = parse_cypher('MATCH (t) WHERE t.status = "old" REMOVE t.status RETURN t.status')
    execution = compile_cypher_ast(ast, status_ws)
    assert execution.result is not None
    assert execution.result.rows == ((None,),)


def test_set_with_return_orders_by_the_values_after_the_write(status_ws):
    ast = parse_cypher("MATCH (t) SET t.status = t.uuid RETURN t.uuid ORDER BY t.status DESC")
    execution = compile_cypher_ast(ast, status_ws)
    assert execution.result is not None
    assert [row[0] for row in execution.result.rows] == ["c", "b", "a"]


def test_set_undeclared_var_rejected(status_ws):
    ast = parse_cypher("MATCH (t) SET u.x = 1")
    with pytest.raises(CypherError):
        compile_cypher_ast(ast, status_ws)


def test_set_unknown_function_rejected(status_ws):
    ast = parse_cypher("MATCH (t) SET t.x = nope(t.id)")
    with pytest.raises(CypherError):
        compile_cypher_ast(ast, status_ws)


def test_set_field_ref_undeclared_var_rejected(status_ws):
    ast = parse_cypher("MATCH (t) SET t.x = u.y")
    with pytest.raises(CypherError):
        compile_cypher_ast(ast, status_ws)


def test_set_conflict_raises(make_workspace):
    spec = {
        "a.md": {"frontmatter": {"uuid": "a", "next": "b.md"}, "body": "a\n"},
        "b.md": {"frontmatter": {"uuid": "b", "label": "B"}, "body": "b\n"},
        "c.md": {"frontmatter": {"uuid": "c", "next": "b.md"}, "body": "c\n"},
    }
    ws = make_workspace(spec)
    # Two bindings (a→b and c→b) both write a.label = "from c" / "from a" via b.
    # Construct a query that writes to b's label using two different sources:
    # MATCH (x)-[:next]->(b) SET b.from = x.uuid
    ast = parse_cypher("MATCH (x)-[:next]->(b) SET b.label = x.uuid")
    with pytest.raises(CypherError, match="SET conflict"):
        compile_cypher_ast(ast, ws)


def test_set_identical_value_collision_is_noop(make_workspace):
    spec = {
        "a.md": {"frontmatter": {"uuid": "a", "next": "b.md"}, "body": "a\n"},
        "b.md": {"frontmatter": {"uuid": "b"}, "body": "b\n"},
        "c.md": {"frontmatter": {"uuid": "c", "next": "b.md"}, "body": "c\n"},
    }
    ws = make_workspace(spec)
    ast = parse_cypher('MATCH (x)-[:next]->(b) SET b.checked = "yes"')
    execution = compile_cypher_ast(ast, ws)
    assert execution.plan is not None
    pids = [op.packet_id for op in execution.plan.ops]
    assert pids == ["b.md"]


def test_append_op_writes_list(make_workspace):
    spec = {
        "a.md": {"frontmatter": {"uuid": "a", "tags": ["one"]}, "body": "a\n"},
        "b.md": {"frontmatter": {"uuid": "b"}, "body": "b\n"},
    }
    ws = make_workspace(spec)
    ast = parse_cypher('MATCH (t) SET t.tags += "two"')
    plan = compile_cypher_ast(ast, ws).plan
    plan.apply(confirm=False)
    assert ws.packets["a.md"].as_plain()["tags"] == ["one", "two"]
    assert ws.packets["b.md"].as_plain()["tags"] == ["two"]


def test_append_and_set_same_field_conflict(make_workspace):
    spec = {"a.md": {"frontmatter": {"uuid": "a", "tags": []}, "body": "a\n"}}
    ws = make_workspace(spec)
    ast = parse_cypher('MATCH (t) SET t.tags = ["x"], t.tags += "y"')
    with pytest.raises(CypherError, match="conflict"):
        compile_cypher_ast(ast, ws)


def test_append_initializes_when_field_absent(make_workspace):
    """`SET t.f += v` on a missing field initializes to `[v]` (locked-in divergence)."""
    spec = {"a.md": {"frontmatter": {"uuid": "a"}, "body": "a\n"}}
    ws = make_workspace(spec)
    ast = parse_cypher('MATCH (t) SET t.tags += "first"')
    compile_cypher_ast(ast, ws).plan.apply(confirm=False)
    assert ws.packets["a.md"].as_plain()["tags"] == ["first"]


def test_append_with_list_valued_rhs_nests(make_workspace):
    """`+=` appends the RHS as a single element, even when the RHS is itself a list.

    Diverges from Python's `list += list` extend; pinned for the divergences doc.
    """
    spec = {
        "a.md": {
            "frontmatter": {"uuid": "a", "tags": ["one"], "extras": ["two", "three"]},
            "body": "a\n",
        }
    }
    ws = make_workspace(spec)
    ast = parse_cypher("MATCH (t) SET t.tags += t.extras")
    compile_cypher_ast(ast, ws).plan.apply(confirm=False)
    assert list(ws.packets["a.md"].as_plain()["tags"]) == ["one", ["two", "three"]]


def test_append_to_non_list_field_errors(make_workspace):
    """`+=` against a non-list, non-absent field reports an error per packet."""
    spec = {"a.md": {"frontmatter": {"uuid": "a", "tags": "single"}, "body": "a\n"}}
    ws = make_workspace(spec)
    ast = parse_cypher('MATCH (t) SET t.tags += "more"')
    report = compile_cypher_ast(ast, ws).plan.apply(confirm=False)
    assert report.errors and "non-list" in report.errors[0][1]
    assert ws.packets["a.md"].as_plain()["tags"] == "single"


def test_set_list_literal_writes_list(make_workspace):
    spec = {"a.md": {"frontmatter": {"uuid": "a"}, "body": "a\n"}}
    ws = make_workspace(spec)
    ast = parse_cypher('MATCH (t) SET t.tags = ["red", "green"]')
    plan = compile_cypher_ast(ast, ws).plan
    plan.apply(confirm=False)
    assert ws.packets["a.md"].as_plain()["tags"] == ["red", "green"]


def test_set_with_not_toggles_bool(make_workspace):
    spec = {
        "a.md": {"frontmatter": {"uuid": "a", "flag": True}, "body": "a\n"},
        "b.md": {"frontmatter": {"uuid": "b", "flag": False}, "body": "b\n"},
    }
    ws = make_workspace(spec)
    ast = parse_cypher("MATCH (t) SET t.flag = NOT t.flag")
    plan = compile_cypher_ast(ast, ws).plan
    plan.apply(confirm=False)
    assert ws.packets["a.md"].as_plain()["flag"] is False
    assert ws.packets["b.md"].as_plain()["flag"] is True


def test_where_uses_virtual_path(make_workspace):
    spec = {
        "docs/a.md": {"frontmatter": {"uuid": "a"}, "body": "a\n"},
        "docs/b.md": {"frontmatter": {"uuid": "b"}, "body": "b\n"},
    }
    ws = make_workspace(spec)
    ast = parse_cypher('MATCH (t) WHERE t.path = "docs/a.md" SET t.label = "first"')
    plan = compile_cypher_ast(ast, ws).plan
    pids = [op.packet_id for op in plan.ops]
    assert pids == ["docs/a.md"]


def test_where_uses_virtual_slug(make_workspace):
    spec = {
        "docs/alpha.md": {"frontmatter": {"uuid": "a"}, "body": "a\n"},
        "docs/bravo.md": {"frontmatter": {"uuid": "b"}, "body": "b\n"},
    }
    ws = make_workspace(spec)
    ast = parse_cypher('MATCH (t) WHERE t.slug = "alpha" SET t.label = "x"')
    plan = compile_cypher_ast(ast, ws).plan
    pids = [op.packet_id for op in plan.ops]
    assert pids == ["docs/alpha.md"]


def test_where_uses_pseudo_path(make_workspace):
    spec = {
        "docs/a.md": {"frontmatter": {"uuid": "a"}, "body": "a\n"},
        "docs/b.md": {"frontmatter": {"uuid": "b"}, "body": "b\n"},
    }
    ws = make_workspace(spec)
    ast = parse_cypher('MATCH (t) WHERE t._path = "docs/a.md" SET t.label = "first"')
    plan = compile_cypher_ast(ast, ws).plan
    assert [op.packet_id for op in plan.ops] == ["docs/a.md"]


def test_where_uses_pseudo_id(make_workspace):
    ws = make_workspace({"docs/a.md": {"frontmatter": {"uuid": "a"}, "body": "a\n"}})
    ast = parse_cypher('MATCH (t) WHERE t._id = "docs/a.md" SET t.label = "x"')
    plan = compile_cypher_ast(ast, ws).plan
    assert [op.packet_id for op in plan.ops] == ["docs/a.md"]


def test_pseudo_path_not_shadowed_by_frontmatter(make_workspace):
    ws = make_workspace(
        {
            "docs/a.md": {
                "frontmatter": {"uuid": "a", "_path": "lying"},
                "body": "a\n",
            },
        }
    )
    ast = parse_cypher('MATCH (t) WHERE t._path = "docs/a.md" RETURN t')
    result = compile_cypher_ast(ast, ws).result
    assert result.rows == (("docs/a.md",),)


def test_set_on_pseudo_field_rejected(make_workspace):
    ws = make_workspace({"docs/a.md": {"frontmatter": {"uuid": "a"}, "body": "a\n"}})
    with pytest.raises(CypherError, match="cannot SET pseudo-field t._path"):
        compile_cypher_ast(parse_cypher('MATCH (t) SET t._path = "x"'), ws)


def test_remove_on_pseudo_field_rejected(make_workspace):
    ws = make_workspace({"docs/a.md": {"frontmatter": {"uuid": "a"}, "body": "a\n"}})
    with pytest.raises(CypherError, match="cannot REMOVE pseudo-field t._id"):
        compile_cypher_ast(parse_cypher("MATCH (t) REMOVE t._id"), ws)


# -- binary `+` (task 0026) -------------------------------------------------


def test_binary_plus_list_plus_list_extends(make_workspace):
    """`list + list` extends — directly contrasts with `test_append_with_list_valued_rhs_nests`."""
    spec = {
        "a.md": {
            "frontmatter": {"uuid": "a", "tags": ["one"], "extras": ["two", "three"]},
            "body": "a\n",
        }
    }
    ws = make_workspace(spec)
    ast = parse_cypher("MATCH (t) SET t.tags = t.tags + t.extras")
    compile_cypher_ast(ast, ws).plan.apply(confirm=False)
    assert list(ws.packets["a.md"].as_plain()["tags"]) == ["one", "two", "three"]


def test_binary_plus_list_plus_scalar_appends(make_workspace):
    spec = {"a.md": {"frontmatter": {"uuid": "a", "tags": ["one", "two"]}, "body": "a\n"}}
    ws = make_workspace(spec)
    ast = parse_cypher('MATCH (t) SET t.tags = t.tags + "three"')
    compile_cypher_ast(ast, ws).plan.apply(confirm=False)
    assert list(ws.packets["a.md"].as_plain()["tags"]) == ["one", "two", "three"]


def test_binary_plus_scalar_plus_list_prepends(make_workspace):
    spec = {"a.md": {"frontmatter": {"uuid": "a", "tags": ["two", "three"]}, "body": "a\n"}}
    ws = make_workspace(spec)
    ast = parse_cypher('MATCH (t) SET t.tags = "one" + t.tags')
    compile_cypher_ast(ast, ws).plan.apply(confirm=False)
    assert list(ws.packets["a.md"].as_plain()["tags"]) == ["one", "two", "three"]


def test_binary_plus_string_plus_string(make_workspace):
    spec = {"a.md": {"frontmatter": {"uuid": "a", "title": "draft"}, "body": "a\n"}}
    ws = make_workspace(spec)
    ast = parse_cypher('MATCH (t) SET t.title = t.title + "_v2"')
    compile_cypher_ast(ast, ws).plan.apply(confirm=False)
    assert ws.packets["a.md"].as_plain()["title"] == "draft_v2"


@pytest.mark.parametrize(
    "expr,expected",
    [
        ("1 + 2", 3),
        ("1 + 2.5", 3.5),
        ("0.5 + 0.25", 0.75),
    ],
)
def test_binary_plus_numbers(make_workspace, expr, expected):
    spec = {"a.md": {"frontmatter": {"uuid": "a"}, "body": "a\n"}}
    ws = make_workspace(spec)
    ast = parse_cypher(f"MATCH (t) SET t.n = {expr}")
    compile_cypher_ast(ast, ws).plan.apply(confirm=False)
    assert ws.packets["a.md"].as_plain()["n"] == expected


def test_binary_plus_mixed_type_is_per_packet_error(make_workspace):
    """`"a" + 1` errors per packet; other packets succeed (mirrors `+=` non-list)."""
    spec = {
        "bad.md": {"frontmatter": {"uuid": "bad", "year": 2024}, "body": "bad\n"},
        "good.md": {"frontmatter": {"uuid": "good", "year": "2024"}, "body": "good\n"},
    }
    ws = make_workspace(spec)
    # year is int on bad.md, str on good.md — only the int packet errors.
    ast = parse_cypher('MATCH (t) SET t.label = t.year + " summary"')
    report = compile_cypher_ast(ast, ws).plan.apply(confirm=False)
    assert report.errors == [("bad.md", "cannot add int and str")]
    assert "good.md" in report.written
    assert ws.packets["good.md"].as_plain()["label"] == "2024 summary"
    assert "label" not in ws.packets["bad.md"].as_plain()


def test_binary_plus_none_propagates(make_workspace):
    """`None` on either side yields `None`; the field is set to YAML null."""
    spec = {"a.md": {"frontmatter": {"uuid": "a"}, "body": "a\n"}}
    ws = make_workspace(spec)
    ast = parse_cypher('MATCH (t) SET t.x = t.missing + "suffix"')
    compile_cypher_ast(ast, ws).plan.apply(confirm=False)
    plain = ws.packets["a.md"].as_plain()
    assert "x" in plain
    assert plain["x"] is None


def test_binary_plus_left_associative_chaining(make_workspace):
    """`t.list + [1] + [2]` chains as `(t.list + [1]) + [2]`."""
    spec = {"a.md": {"frontmatter": {"uuid": "a", "list": [0]}, "body": "a\n"}}
    ws = make_workspace(spec)
    ast = parse_cypher("MATCH (t) SET t.list = t.list + [1] + [2]")
    compile_cypher_ast(ast, ws).plan.apply(confirm=False)
    assert list(ws.packets["a.md"].as_plain()["list"]) == [0, 1, 2]


def test_binary_plus_inside_list_lit(make_workspace):
    spec = {"a.md": {"frontmatter": {"uuid": "a", "first": "alpha"}, "body": "a\n"}}
    ws = make_workspace(spec)
    ast = parse_cypher('MATCH (t) SET t.tags = [t.first + "_suffix", "literal"]')
    compile_cypher_ast(ast, ws).plan.apply(confirm=False)
    assert list(ws.packets["a.md"].as_plain()["tags"]) == ["alpha_suffix", "literal"]


def test_binary_plus_inside_func_call(make_workspace):
    """Operands carry through nested calls. `field(resolve(t.id + "_v2", "id"), "title")`
    composes against an `id` resolver and a workspace where ids are versioned."""
    from fmql.resolvers import IdResolver

    spec = {
        "a.md": {"frontmatter": {"id": "alpha_v2", "title": "Alpha v2"}, "body": "a\n"},
        "b.md": {"frontmatter": {"id": "beta", "ref_id": "alpha"}, "body": "b\n"},
    }
    ws = make_workspace(spec)
    ws.resolvers["ref_id"] = IdResolver()
    ast = parse_cypher(
        'MATCH (t) WHERE t.id = "beta" '
        'SET t.referenced_title = field(resolve(t.ref_id + "_v2", "id"), "title")'
    )
    compile_cypher_ast(ast, ws).plan.apply(confirm=False)
    assert ws.packets["b.md"].as_plain()["referenced_title"] == "Alpha v2"


def test_parse_plus_eq_takes_precedence_over_plus():
    """`SET t.f += t.g + "x"` parses as `t.f += (t.g + "x")`."""
    from fmql.cypher.ast import BinaryOp

    ast = parse_cypher('MATCH (t) SET t.f += t.g + "x"')
    (item,) = ast.set_items
    assert item.op == "append"
    assert isinstance(item.expr, BinaryOp)
    assert item.expr.op == "add"


def test_parse_not_binds_tighter_than_plus():
    """`NOT a + b` parses as `(NOT a) + b` — `NOT` is unary above `+`."""
    from fmql.cypher.ast import BinaryOp, UnaryOp

    ast = parse_cypher("MATCH (t) SET t.x = NOT t.flag + t.tail")
    (item,) = ast.set_items
    assert isinstance(item.expr, BinaryOp)
    assert isinstance(item.expr.left, UnaryOp)
    assert item.expr.left.op == "not"


# ---------- backtick-quoted field names ----------


@pytest.fixture
def hyphen_set_ws(make_workspace):
    spec = {
        "tasks/a.md": {
            "frontmatter": {
                "uuid": "a",
                "org-type": "old",
                "tags": ["x"],
                "first-name": "Ada",
                "last-name": "Lovelace",
            },
            "body": "a\n",
        },
        "tasks/b.md": {
            "frontmatter": {
                "uuid": "b",
                "org-type": "old",
                "first-name": "Linus",
                "last-name": "Torvalds",
            },
            "body": "b\n",
        },
    }
    return make_workspace(spec)


def test_set_backtick_field_writes_file(hyphen_set_ws):
    ast = parse_cypher('MATCH (t) SET t.`org-type` = "vendor"')
    execution = compile_cypher_ast(ast, hyphen_set_ws)
    report = execution.plan.apply(confirm=False)
    assert sorted(report.written) == ["tasks/a.md", "tasks/b.md"]
    a = hyphen_set_ws.packets["tasks/a.md"].as_plain()
    assert a["org-type"] == "vendor"
    b = hyphen_set_ws.packets["tasks/b.md"].as_plain()
    assert b["org-type"] == "vendor"


def test_set_backtick_plus_eq_appends(hyphen_set_ws):
    ast = parse_cypher('MATCH (t) WHERE t.uuid = "a" SET t.`tags` += "y"')
    execution = compile_cypher_ast(ast, hyphen_set_ws)
    execution.plan.apply(confirm=False)
    a = hyphen_set_ws.packets["tasks/a.md"].as_plain()
    assert list(a["tags"]) == ["x", "y"]


def test_set_backtick_plus_eq_parses_same_as_bare():
    """`SET t.`tags` += "x"` and `SET t.tags += "x"` produce identical SetItems."""
    from fmql.cypher.ast import LiteralExpr, SetItem

    bare = parse_cypher('MATCH (t) SET t.tags += "x"')
    ticked = parse_cypher('MATCH (t) SET t.`tags` += "x"')
    assert bare.set_items == ticked.set_items
    assert bare.set_items == (
        SetItem(var="t", field="tags", expr=LiteralExpr(value="x"), op="append"),
    )


def test_set_backtick_binary_plus_concat(hyphen_set_ws):
    """Backtick operands flow through binary + the same as bare idents."""
    ast = parse_cypher('MATCH (t) SET t.`display-name` = t.`first-name` + " " + t.`last-name`')
    execution = compile_cypher_ast(ast, hyphen_set_ws)
    execution.plan.apply(confirm=False)
    a = hyphen_set_ws.packets["tasks/a.md"].as_plain()
    assert a["display-name"] == "Ada Lovelace"
    b = hyphen_set_ws.packets["tasks/b.md"].as_plain()
    assert b["display-name"] == "Linus Torvalds"


def test_set_backtick_validator_no_undeclared_var_complaint(hyphen_set_ws):
    """Pin: backticked field on both sides round-trips through validator."""
    ast = parse_cypher('MATCH (t) SET t.`org-type` = t.`org-type` + "_v2"')
    execution = compile_cypher_ast(ast, hyphen_set_ws)  # must not raise
    execution.plan.apply(confirm=False)
    a = hyphen_set_ws.packets["tasks/a.md"].as_plain()
    assert a["org-type"] == "old_v2"


def test_set_backtick_pseudo_field_still_rejected(hyphen_set_ws):
    """Backtick-escaping `_id` does not bypass the pseudo-field reject."""
    ast = parse_cypher('MATCH (t) SET t.`_id` = "x"')
    with pytest.raises(CypherError):
        compile_cypher_ast(ast, hyphen_set_ws)
