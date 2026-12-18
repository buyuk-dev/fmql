---
$schema: wanda-ide/spec/1
id: '0028'
title: 'Let a quoted string in a Cypher query hold a keyword'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, cypher]
batch: cypher
ac:
  - id: ac-1
    text: '`MATCH (n) WHERE n.title = "CALL me" RETURN n` runs and returns the documents titled `CALL me`.'
    state: done
  - id: ac-2
    text: 'A quoted string that holds `WITH`, `UNION` or `min(` no longer gets a query refused.'
    state: done
  - id: ac-3
    text: 'A query that uses an unsupported construct outside a quoted string is still refused, with the same message.'
    state: done
  - id: ac-4
    text: 'Tests cover each of these cases.'
    state: done
runs:
  - 20261218T001356Z-batch-cypher-0004
---

# Let a quoted string in a Cypher query hold a keyword

## Goal

fmql looks for unsupported Cypher keywords in the raw query text, so it also finds them inside quoted strings and refuses a valid query. Look for them outside strings only.

## Report

- ac-1: `_check_unsupported` in `packages/fmql/src/fmql/cypher/compile.py` now checks a copy of the query with quoted strings and backtick names blanked (`_blank_quoted`; ADR `docs/decisions/0021-cypher-unsupported-check-skips-quoted-text.md`). `test_exec_string_holding_keyword` in `packages/fmql/tests/test_cypher.py` runs `MATCH (n) WHERE n.title = "CALL me" RETURN n` and gets exactly the two documents titled `CALL me` (not `CALL me later`). Passes; fails on the old code with `CypherUnsupported`.
- ac-2: `test_construct_inside_quoted_text_not_refused` in `packages/fmql/tests/test_cypher.py` parses queries whose strings hold `WITH`, `UNION`, `min(`, `CALL` (in WHERE, RETURN and SET), an escaped quote around `WITH`, `, (b) <-[c]`, and a backtick field named `UNION`. All 8 pass; all 8 fail on the old code (HEAD source on `PYTHONPATH`).
- ac-3: `test_construct_outside_quoted_text_still_refused` in `packages/fmql/tests/test_cypher.py` asserts the exact old messages for `WITH`, `UNION` and `min(` used outside strings in queries that also hold strings, including after an escaped quote and after a `"` inside a backtick name. All 5 pass, on the old code as well, so the messages are unchanged; the existing `test_unsupported_constructs_raise`, `test_reverse_direction_unsupported` and `test_multi_pattern_match_unsupported` still pass.
- ac-4: The three tests above cover the cases: ac-1 by `test_exec_string_holding_keyword`, ac-2 by `test_construct_inside_quoted_text_not_refused`, ac-3 by `test_construct_outside_quoted_text_still_refused`; 14 cases, all passing (`uv run pytest` by name, log in the run's `tests/` folder).
