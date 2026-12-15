---
id: '0004'
title: Regression tests for the Cypher engine
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, tests]
ac:
  - id: ac-1
    text: 'Tests run `compile_cypher` with `WHERE n.x >= <v>` and `WHERE n.x <= <v>` on ints, floats, strings and dates, and assert that the boundary value matches, that values of another YAML type (`bool` against `int`, `date` against `datetime`) and missing fields match neither, and that the results equal `Query.where(x__gte=...)` / `Query.where(x__lte=...)` on the same workspace (the contract that WHERE compiles to `filters._OPS`).'
    state: open
  - id: ac-2
    text: 'Tests on a chain or cycle fixture (`cycles_ws`, or the `blocked_by` chain) pin the variable-length forms `*n` and `*..b`: the rows they return, and that `parse_cypher` gives the same `(lo, hi)` bounds as `*1..n` and `*1..b`. The `*n` test carries a comment that fmql reads `*n` as `1..n`, not as exactly `n` hops as Neo4j does, and that ADR 0008 does not list this.'
    state: open
  - id: ac-3
    text: 'Tests pin the range errors and edges as they are now: `*0` raises `CypherError` (`invalid range *0`), `*3..1` raises `CypherError`, and `*..0`, which the parser does not check, is pinned as it behaves now (the rows it returns, or the error it raises).'
    state: open
  - id: ac-4
    text: 'The parametrized `test_unsupported_constructs_raise` in `packages/fmql/tests/test_cypher.py` (or a sibling test) also covers `allShortestPaths`, `UNION`, `CALL`, `min(`, `max(` and `collect(`, asserting `CypherUnsupported` and its message for each (`<KEYWORD> is not supported in fmql cypher subset`, or `aggregation function <name>() is not supported; only count() is`).'
    state: open
  - id: ac-5
    text: 'A test pins the known bug that `_check_unsupported` matches keywords in the raw text: `MATCH (n) WHERE n.title = "CALL me" RETURN n` raises `CypherUnsupported` with `CALL is not supported`, and so does a string literal holding `WITH` or `min(`; a lower-case `"call me"` parses. The test asserts the current behaviour and carries a comment naming the bug (`.wanda/architecture/architecture.md`, "Interfaces" → `cypher`).'
    state: open
  - id: ac-6
    text: 'A CLI test runs `fmql query ''MATCH (n) WHERE n.title = "CALL me" RETURN n''` through `CliRunner` and asserts exit code 2 and `error: CALL is not supported in fmql cypher subset` on stderr, with the same known-bug comment.'
    state: open
  - id: ac-7
    text: 'The new tests are plain `def test_<behaviour>()` functions in `packages/fmql/tests/test_cypher.py` and `packages/fmql/tests/cli/test_query_cmd_cypher.py`, using the fixtures in `packages/fmql/tests/conftest.py` or `make_workspace`, and read no clock, randomness or network (no `today`/`now` sentinels in the asserted values).'
    state: open
  - id: ac-8
    text: '`make test` and `make lint` pass from the repository root, and no file under `packages/fmql/src/` changed.'
    state: open
---

# Regression tests for the Cypher engine

## Goal

Pin the parts of the Cypher subset no test exercises: `>=`/`<=`, the `*n` and `*..b` ranges, and the full list of constructs `_check_unsupported` rejects, including its known bug with keywords inside string literals.

## Notes

- From `.wanda/architecture/tests.md`, "Undercovered components" → `cypher`:
  - the comparison operators `>=` and `<=` in WHERE;
  - the variable-length relations `*n` and `*..b` (only `*` and `*a..b` are tested: `test_cypher.py` line 50 and line 258);
  - rejection of `allShortestPaths`, `UNION`, `CALL`, `min(`, `max(` and `collect(`; the parametrized `test_cypher.py::test_unsupported_constructs_raise` (around line 107) covers the others;
  - rejection of an upper-case keyword inside a string literal.
- What the code does (`packages/fmql/src/fmql/cypher/`):
  - `grammar.lark` lines 41–44: `star_spec: "*" range_spec?`, with `range_both` (`a..b`), `range_max` (`n`) and `range_upper_only` (`..b`).
  - `compile.py` lines 172–193: `range_max` returns `("__star__", 1, hi)` and rejects `hi < 1`; `range_upper_only` returns `("__star__", 1, hi)` with no check; `range_both` rejects `lo < 0 or hi < lo`. So `*n` means 1 to n hops. `tests.md` calls `*n` "exact"; the code is what holds. Test it as it is and say so in a comment; do not change the grammar here.
  - `compile.py` lines 52–85: `_UNSUPPORTED_KEYWORDS` (case-sensitive `\bKEYWORD\b` regexes), `_AGG_FN_RE` (`sum|avg|min|max|collect` followed by `(`, case-insensitive), the reverse-arrow and comma-pattern checks. They run on the raw text before parsing (`_check_unsupported(text)`, line 496), so they also match inside string literals.
  - `compile.py` lines 45–47 map `>=` to `gte` and `<=` to `lte`.
- Contracts, from `.wanda/architecture/architecture.md` ("Contracts" → "`cypher` → `query`"): WHERE compiles to `query`'s `ExprNode` tree and is evaluated with `filters._OPS`, so comparisons are type-strict and missing fields match no comparison operator.
- Known bug: `WHERE n.title = "CALL me"` fails with `CALL is not supported`. The project has no `xfail` usage and no custom markers (`tests.md`, "Frameworks"), so mark it with a comment naming the bug, and assert the current behaviour.
- Test conventions: pytest, plain functions, `pytest.mark.parametrize` where a list of cases fits (as in `test_unsupported_constructs_raise`); `CliRunner` for the CLI.
