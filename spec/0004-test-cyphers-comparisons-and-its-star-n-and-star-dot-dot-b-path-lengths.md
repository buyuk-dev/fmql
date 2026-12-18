---
$schema: wanda-ide/spec/1
id: '0004'
title: 'Test Cypher''s >= and <= comparisons and its *n and *..b path lengths'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests]
batch: cypher
ac:
  - id: ac-1
    text: 'A value equal to the bound matches both `>=` and `<=`, for whole numbers, decimals, text and dates.'
    state: done
  - id: ac-2
    text: 'A value of another YAML type, such as a true-or-false value against a number, or a missing field, matches neither.'
    state: done
  - id: ac-3
    text: 'Each comparison returns the same documents as the `gte` or `lte` keyword filter on the same workspace.'
    state: done
  - id: ac-4
    text: 'On a chain of documents, a test pins the rows that `*n` and `*..b` return.'
    state: done
  - id: ac-5
    text: 'A test finds that `*n` and `*..b` mean the same as `*1..n` and `*1..b`.'
    state: done
  - id: ac-6
    text: 'A comment in the test says that fmql reads `*n` as one to n hops, while Neo4j reads it as exactly n.'
    state: done
  - id: ac-7
    text: 'A test finds that `*0` and `*3..1` are errors, and pins what `*..0` does today.'
    state: done
  - id: ac-8
    text: 'Only test files change.'
    state: done
runs:
  - 20261218T001356Z-batch-cypher-0004
---

# Test Cypher's >= and <= comparisons and its *n and *..b path lengths

## Goal

`>=` and `<=` in a WHERE, and the path lengths `*n` and `*..b`, have no test. Pin them as they behave today.

## Report

- ac-1: Added `packages/fmql/tests/test_cypher_bounds.py`; `test_value_equal_to_bound_matches_both` runs `>=` and `<=` against a bound of `5`, `2.5`, `"mango"` and `today+0d` (today pinned by monkeypatching `fmql.dates.today`) and finds `equal.md`, whose value equals the bound, in both results. Passes (`uv run pytest` on the test by name).
- ac-2: `test_other_type_or_missing_field_matches_neither` in `packages/fmql/tests/test_cypher_bounds.py`: for each bound, the union of the `>=` and `<=` results is exactly below/equal/above, so `boolean.md` (true/false against a number, decimal, text or date), `other_type.md` (`"5"` against `5`, `5` against `"mango"`, a date-like string against a date, ...) and `missing.md` (no such field) match neither. Passes.
- ac-3: `test_comparison_matches_keyword_filter` in `packages/fmql/tests/test_cypher_bounds.py` asserts, for each of the four bounds and both operators, that the Cypher result equals `Query(ws).where(<field>__gte=...)` / `__lte=...` on the same workspace, and pins that set. Passes (8 cases).
- ac-4: `test_star_n_and_star_dot_dot_b_rows` in `packages/fmql/tests/test_cypher_bounds.py` builds the chain a -> b -> c -> d along `next` (`UuidResolver`) and pins the five rows that `*2` and `*..2` each return. Passes.
- ac-5: `test_star_n_and_star_dot_dot_b_mean_one_to_n` in `packages/fmql/tests/test_cypher_bounds.py`, for n = 1..4: `*n` and `*..n` both parse to `(min_hops, max_hops) == (1, n)` and return the same rows as `*1..n` on the chain. Passes.
- ac-6: The comment above `test_star_n_and_star_dot_dot_b_mean_one_to_n` in `packages/fmql/tests/test_cypher_bounds.py` says fmql reads `*n` as one to n hops, the same as `*1..n`, while Neo4j reads `*n` as exactly n hops.
- ac-7: `test_zero_or_inverted_range_is_error` in `packages/fmql/tests/test_cypher_bounds.py` finds that `*0` and `*3..1` raise `CypherError` ("invalid range *0" / "invalid range *3..1"); `test_star_dot_dot_zero_returns_no_rows` pins that `*..0` is not refused, parses to `(1, 0)` and returns no rows. Passes.
- ac-8: This task's change is the new test file `packages/fmql/tests/test_cypher_bounds.py` only; no source file changes for it (`git status`).
