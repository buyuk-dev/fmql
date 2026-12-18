---
$schema: wanda-ide/spec/1
id: '0026'
title: 'Test that a search narrows a query and keeps its order'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests]
batch: query
ac:
  - id: ac-1
    text: 'A query with a search passes the location it is given to the search index, and does not ask for the default one.'
    state: done
  - id: ac-2
    text: 'A search asks the index for as many hits as the workspace has documents, and for one on an empty workspace.'
    state: done
  - id: ac-3
    text: 'Hits that come back out of order, with different scores, are returned in document order.'
    state: done
  - id: ac-4
    text: 'A hit that names no document in the workspace is dropped.'
    state: done
  - id: ac-5
    text: 'Only test files change.'
    state: done
runs:
  - 20261218T000908Z-batch-query-0003
---

# Test that a search narrows a query and keeps its order

## Goal

A search narrows the documents a query returns, and keeps their order. Only the default location is tested. Pin the rest of how a query uses a search.

## Report

- ac-1: `packages/fmql/tests/test_search.py::test_query_search_passes_given_location`: a fake indexed backend, registered by the new `fake_index` fixture, records that it was queried with `/elsewhere/index`, the location given to `Query.search`, and that it was never asked for `default_location`. Ran by node id with `uv run pytest` (40 cases passed).
- ac-2: `test_search.py::test_query_search_asks_for_one_hit_per_document` (three documents: `k` is 3) and `test_query_search_asks_for_one_hit_on_empty_workspace` (no documents: `k` is 1, and the query returns no ids). Ran by node id with `uv run pytest` (40 cases passed).
- ac-3: `test_search.py::test_query_search_returns_hits_in_document_order`: the index returns `c.md` (score 0.9) and then `a.md` (score 0.2), and the query returns `["a.md", "c.md"]`. Ran by node id with `uv run pytest` (40 cases passed).
- ac-4: `test_search.py::test_query_search_drops_hit_for_unknown_document`: the index returns `ghost.md`, which is not in the workspace, and `b.md`, and the query returns `["b.md"]`. Ran by node id with `uv run pytest` (40 cases passed).
- ac-5: `git status` shows only `packages/fmql/tests/test_search.py` for this task, besides this task file.
