---
id: 0033
title: Dense search clamps fetch_k to the sqlite-vec limit
status: accepted
date: 2026-12-18
context_task: 0046
---

## Context

The semantic backend asks the dense search for `max(k * 4, 50)` candidates and passes that as the vec0 `k`. sqlite-vec rejects a knn `k` above 4096 with `SQLError: k value in knn query too large`. So `fmql search -k 1025 --backend semantic`, and `fmql query --search ... --index semantic` on a workspace of more than 1024 files, crashed.

## Decision

- `dense_search` clamps `fetch_k` to `MAX_KNN_K = 4096`, the sqlite-vec limit, in one place, so every caller is covered.
- It does not clamp to the index's row count: vec0 accepts a `k` above the row count and returns every row, so that clamp would cost a count query and gain nothing.

## Consequences

- A `k` above 1024 returns hits instead of raising. The dense candidates are capped at 4096, so a vault of more than 4096 files gets at most 4096 dense hits (sparse search is not capped this way).
- If sqlite-vec changes its limit, `MAX_KNN_K` is the one value to change.
