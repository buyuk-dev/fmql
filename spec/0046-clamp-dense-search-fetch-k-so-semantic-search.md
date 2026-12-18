---
$schema: wanda-ide/spec/2
id: 46
title: Clamp dense search fetch_k so semantic search works on large workspaces
status: done
priority: 1
tags:
  - tech-debt
from: 0009-make-one-fmql-agent-skill-with-semantic-search-in-a-reference-file
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "Semantic search crashes when it needs over 4096 dense candidates (packages/fmql-semantic/src/fmql_semantic/backend.py:120). What is wrong: fetch_k = max(k * 4, 50) is passed as the vec0 k, which sqlite-vec caps at 4096. So `fmql search -k 1025 --backend semantic`, and `fmql query --search ... --index semantic` on any workspace of more than 1024 files (where k is the file count, fmql/query.py:206), fail with an uncaught SQLError: 'k value in knn query too large'. Why it matters: Narrowing a query with the semantic backend fails outright on any vault of more than 1024 files. What to do: Dense search clamps fetch_k to sqlite-vec's limit, or to the index's row count, and a test covers a k above 1024."
    state: done
description: The semantic backend passes fetch_k = max(k * 4, 50) to sqlite-vec, which caps k at 4096, so narrowing a query on a vault over 1024 files raises an uncaught SQLError.
runs:
  - 20261218T004005Z-0046-clamp-dense-search-fetch-k-so-semantic-search
---

# Clamp dense search fetch_k so semantic search works on large workspaces

## Goal

Semantic search crashes when it needs over 4096 dense candidates (packages/fmql-semantic/src/fmql_semantic/backend.py:120). What is wrong: fetch_k = max(k * 4, 50) is passed as the vec0 k, which sqlite-vec caps at 4096. So `fmql search -k 1025 --backend semantic`, and `fmql query --search ... --index semantic` on any workspace of more than 1024 files (where k is the file count, fmql/query.py:206), fail with an uncaught SQLError: 'k value in knn query too large'. Why it matters: Narrowing a query with the semantic backend fails outright on any vault of more than 1024 files. What to do: Dense search clamps fetch_k to sqlite-vec's limit, or to the index's row count, and a test covers a k above 1024.

## Notes

- Found by the run of 0009-make-one-fmql-agent-skill-with-semantic-search-in-a-reference-file on feature/make-one-fmql-agent-skill-with-semantic-search-in-a-reference-file (review 1). The reviewer answered no to `introduced` (that change did not cause it) and yes to: breaks. A serious problem that was already there: tech debt, filed at once with priority 1, so it did not enter the run of 0009-make-one-fmql-agent-skill-with-semantic-search-in-a-reference-file (ADR 0026, 0033, 0061).
- Filed by the harness.

## Report

- ac-1: `dense_search` (packages/fmql-semantic/src/fmql_semantic/dense.py) clamps fetch_k to `MAX_KNN_K = 4096`; vec0 accepts a k above the row count, so no row-count clamp. Added `test_k_above_the_sqlite_vec_limit_still_returns_hits` (dense-only and hybrid, k=1025) in tests/test_query_options.py: it fails with SQLError on the old code and passes now. ADR 0033.
