---
$schema: wanda-ide/spec/1
id: '0024'
title: 'Test expression-tree filters, sorting by several keys, and the gte, lte and not operators'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests]
batch: query
ac:
  - id: ac-1
    text: 'A test filters a query with an expression tree that joins field conditions with and, or and not, and gets the documents it expects.'
    state: done
  - id: ac-2
    text: 'A test sorts a query by two keys, one of them descending and with a set place for missing values, and gets the documents in the order it expects.'
    state: done
  - id: ac-3
    text: 'A value equal to the bound matches both `gte` and `lte`.'
    state: done
  - id: ac-4
    text: 'A value of another YAML type, or a missing field, matches neither `gte` nor `lte`.'
    state: done
  - id: ac-5
    text: '`not` matches the same documents as `ne`, documents without the field included.'
    state: done
  - id: ac-6
    text: 'Only test files change.'
    state: done
runs:
  - 20261218T000908Z-batch-query-0003
---

# Test expression-tree filters, sorting by several keys, and the gte, lte and not operators

## Goal

Three ways to filter and sort a query have no test: an expression tree, several sort keys, and the operators `gte`, `lte` and `not`. Pin them as they behave today.

## Report

- ac-1: `packages/fmql/tests/test_query.py::test_where_expr_joins_and_or_not` filters with `kind == bug AND (severity >= 3 OR labels contains urgent) AND NOT status == closed` through `Query.where_expr` and gets `["a.md", "b.md"]`. The workspace is built so that each of and, or and not drops a document of its own. Ran by node id with `uv run pytest` (40 cases passed).
- ac-2: `test_query.py::test_order_by_two_keys_desc_with_nulls_last` sorts by `status`, then by `priority` descending with `nulls="last"`, and gets `["d.md", "e.md", "c.md", "a.md", "b.md"]`: the documents without a priority come last in each group, where the default for a descending key would put them first. Ran by node id with `uv run pytest` (40 cases passed).
- ac-3: `packages/fmql/tests/test_filters.py::test_value_equal_to_bound_matches_gte_and_lte`, run for an int, a float, a string, a date and a datetime, finds that a value equal to the bound matches both `gte` and `lte`. Ran by node id with `uv run pytest` (40 cases passed).
- ac-4: `test_filters.py::test_other_type_or_missing_matches_neither_gte_nor_lte`, run for a string against an int, a bool against an int and the reverse, a list, a map, a null, a date against a string, a datetime against a date, and a missing field, finds that each matches neither `gte` nor `lte`. Ran by node id with `uv run pytest` (40 cases passed).
- ac-5: `test_query.py::test_not_matches_same_documents_as_ne` filters a workspace that has a document without `status`. `status__not` and `status__ne` give the same ids, `["a.md"]`, and neither includes the document without the field. Ran by node id with `uv run pytest` (40 cases passed).
- ac-6: `git status` shows only `packages/fmql/tests/test_query.py` and `packages/fmql/tests/test_filters.py` for this task, besides this task file.
