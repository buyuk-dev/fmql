---
id: '0046'
title: Clamp dense search fetch_k so semantic search works on large workspaces
status: todo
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
    state: open
description: The semantic backend passes fetch_k = max(k * 4, 50) to sqlite-vec, which caps k at 4096, so narrowing a query on a vault over 1024 files raises an uncaught SQLError.
---

# Clamp dense search fetch_k so semantic search works on large workspaces

## Goal

Semantic search crashes when it needs over 4096 dense candidates (packages/fmql-semantic/src/fmql_semantic/backend.py:120). What is wrong: fetch_k = max(k * 4, 50) is passed as the vec0 k, which sqlite-vec caps at 4096. So `fmql search -k 1025 --backend semantic`, and `fmql query --search ... --index semantic` on any workspace of more than 1024 files (where k is the file count, fmql/query.py:206), fail with an uncaught SQLError: 'k value in knn query too large'. Why it matters: Narrowing a query with the semantic backend fails outright on any vault of more than 1024 files. What to do: Dense search clamps fetch_k to sqlite-vec's limit, or to the index's row count, and a test covers a k above 1024.

## Notes

- Found by the run of 0009-make-one-fmql-agent-skill-with-semantic-search-in-a-reference-file on feature/make-one-fmql-agent-skill-with-semantic-search-in-a-reference-file (review 1). The reviewer answered no to `introduced` (that change did not cause it) and yes to: breaks. A serious problem that was already there: tech debt, filed at once with priority 1, so it did not enter the run of 0009-make-one-fmql-agent-skill-with-semantic-search-in-a-reference-file (ADR 0026, 0033, 0061).
- Filed by the harness.
