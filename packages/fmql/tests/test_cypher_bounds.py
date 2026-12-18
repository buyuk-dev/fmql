"""Cypher's `>=` and `<=` comparisons, and its `*n` and `*..b` path lengths."""

from __future__ import annotations

import re
from datetime import date

import pytest

import fmql.dates
from fmql.cypher import compile_cypher
from fmql.cypher.compile import parse_cypher
from fmql.errors import CypherError
from fmql.query import Query
from fmql.resolvers import UuidResolver

_TODAY = date(2026, 4, 10)

# ---------- >= and <= ----------

# (field, the bound as a Cypher literal, the same bound as a Python value)
_BOUNDS = [
    pytest.param("n", "5", 5, id="whole-number"),
    pytest.param("x", "2.5", 2.5, id="decimal"),
    pytest.param("s", '"mango"', "mango", id="text"),
    pytest.param("d", "today+0d", _TODAY, id="date"),
]

# (Cypher operator, keyword filter operator, the documents both match)
_OPS = [
    pytest.param(">=", "gte", {"equal.md", "above.md"}, id=">="),
    pytest.param("<=", "lte", {"below.md", "equal.md"}, id="<="),
]


@pytest.fixture
def bounds_ws(make_workspace, monkeypatch):
    """For each field: a value below the bound, one equal, one above, a true-or-false
    value, a value of another type, and a document without the field."""
    monkeypatch.setattr(fmql.dates, "today", lambda: _TODAY)
    return make_workspace(
        {
            "below.md": {"n": 4, "x": 2.25, "s": "apple", "d": date(2026, 4, 9)},
            "equal.md": {"n": 5, "x": 2.5, "s": "mango", "d": _TODAY},
            "above.md": {"n": 6, "x": 2.75, "s": "pear", "d": date(2026, 4, 11)},
            "boolean.md": {"n": True, "x": False, "s": True, "d": False},
            "other_type.md": {"n": "5", "x": "2.5", "s": 5, "d": "2026-04-10"},
            "missing.md": {"title": "none of the compared fields"},
        }
    )


def _compare(ws, field: str, op: str, literal: str) -> set[str]:
    res = compile_cypher(f"MATCH (a) WHERE a.{field} {op} {literal} RETURN a", ws)
    return {row[0] for row in res.rows}


@pytest.mark.parametrize("field, literal, _value", _BOUNDS)
def test_value_equal_to_bound_matches_both(bounds_ws, field, literal, _value):
    assert "equal.md" in _compare(bounds_ws, field, ">=", literal)
    assert "equal.md" in _compare(bounds_ws, field, "<=", literal)


@pytest.mark.parametrize("field, literal, _value", _BOUNDS)
def test_other_type_or_missing_field_matches_neither(bounds_ws, field, literal, _value):
    matched = _compare(bounds_ws, field, ">=", literal) | _compare(bounds_ws, field, "<=", literal)
    assert matched == {"below.md", "equal.md", "above.md"}


@pytest.mark.parametrize("op, keyword, expected", _OPS)
@pytest.mark.parametrize("field, literal, value", _BOUNDS)
def test_comparison_matches_keyword_filter(bounds_ws, field, literal, value, op, keyword, expected):
    filtered = set(Query(bounds_ws).where(**{f"{field}__{keyword}": value}).ids())
    assert _compare(bounds_ws, field, op, literal) == filtered == expected


# ---------- *n and *..b ----------


@pytest.fixture
def chain_ws(make_workspace):
    """a -> b -> c -> d along `next`."""
    ws = make_workspace(
        {
            "a.md": {"uuid": "a", "next": "b"},
            "b.md": {"uuid": "b", "next": "c"},
            "c.md": {"uuid": "c", "next": "d"},
            "d.md": {"uuid": "d"},
        }
    )
    ws.resolvers["next"] = UuidResolver()
    return ws


def _query(star: str) -> str:
    return f"MATCH (x)-[:next{star}]->(y) RETURN x, y"


def _hops(star: str) -> tuple[int, int | None]:
    rel = parse_cypher(_query(star)).pattern.rels[0]
    return rel.min_hops, rel.max_hops


def _rows(ws, star: str) -> set[tuple[str, ...]]:
    return {tuple(row) for row in compile_cypher(_query(star), ws).rows}


def test_star_n_and_star_dot_dot_b_rows(chain_ws):
    one_or_two_hops = {
        ("a.md", "b.md"),
        ("a.md", "c.md"),
        ("b.md", "c.md"),
        ("b.md", "d.md"),
        ("c.md", "d.md"),
    }
    assert _rows(chain_ws, "*2") == one_or_two_hops
    assert _rows(chain_ws, "*..2") == one_or_two_hops


# `*n..n` is how to ask for exactly n hops (README, divergences from Neo4j).
def test_star_n_dot_dot_n_rows_are_exactly_n_hops_apart(chain_ws):
    assert _rows(chain_ws, "*2..2") == {("a.md", "c.md"), ("b.md", "d.md")}
    assert _rows(chain_ws, "*3..3") == {("a.md", "d.md")}


# fmql reads `*n` as one to n hops, the same as `*1..n`, while Neo4j reads `*n` as
# exactly n hops. Both read `*..b` as one to b hops.
@pytest.mark.parametrize("n", [1, 2, 3, 4])
def test_star_n_and_star_dot_dot_b_mean_one_to_n(chain_ws, n):
    one_to_n = f"*1..{n}"
    assert _hops(f"*{n}") == _hops(f"*..{n}") == (1, n)
    assert _rows(chain_ws, f"*{n}") == _rows(chain_ws, one_to_n)
    assert _rows(chain_ws, f"*..{n}") == _rows(chain_ws, one_to_n)


@pytest.mark.parametrize("star", ["*0", "*..0", "*3..1"])
def test_zero_or_inverted_range_is_error(star):
    with pytest.raises(CypherError, match=re.escape(f"invalid range {star}")):
        parse_cypher(_query(star))
