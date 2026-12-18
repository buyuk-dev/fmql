---
$schema: wanda-ide/spec/1
id: '0035'
title: 'Test the semantic query options and the scores of each mode'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests, semantic]
batch: semantic
ac:
  - id: ac-1
    text: 'A `fetch_k` smaller than `k` caps the hits of a sparse-only or dense-only query.'
    state: done
  - id: ac-2
    text: '`reranker_top_n` caps how many documents go to the reranker.'
    state: done
  - id: ac-3
    text: 'A reranked query returns at most `reranker_top_n` hits, even when `k` is larger.'
    state: done
  - id: ac-4
    text: 'Hybrid scores equal reciprocal rank fusion with k of 60, worked out in the test from the dense and sparse ranks.'
    state: done
  - id: ac-5
    text: 'Reranked scores are the reranker''s own scores.'
    state: done
  - id: ac-6
    text: 'Dense-only scores are the negated distance: 0 or below, highest first.'
    state: done
  - id: ac-7
    text: 'Sparse-only scores are the negated BM25 score: above 0, highest first.'
    state: done
  - id: ac-8
    text: 'No hit has a snippet, in any mode.'
    state: done
  - id: ac-9
    text: 'Only test files change.'
    state: done
runs:
  - 20261218T002737Z-batch-semantic-0006
---

# Test the semantic query options and the scores of each mode

## Goal

The query options `fetch_k` and `reranker_top_n`, and the score values of each mode, have no test. Pin them as they behave today.

## Report

All in `packages/fmql-semantic/tests/test_query_options.py`; run with pytest, all pass.

- ac-1: `test_fetch_k_below_k_caps_the_hits` (sparse_only and dense_only, `fetch_k=2`, `k=10`).
- ac-2: `test_reranker_top_n_caps_the_documents_sent_to_the_reranker`.
- ac-3: `test_reranked_query_returns_at_most_reranker_top_n_hits`.
- ac-4: `test_hybrid_scores_are_reciprocal_rank_fusion`: expected scores worked out from the dense-only and sparse-only ranks with 1/(60+rank).
- ac-5: `test_reranked_scores_are_the_rerankers_own` (a reranker scoring by document length).
- ac-6: `test_dense_only_scores_are_the_negated_distance`: 0 for the identical text, below 0 for the rest, descending.
- ac-7: `test_sparse_only_scores_are_the_negated_bm25_score`: above 0, descending.
- ac-8: `test_no_hit_has_a_snippet`: hybrid, dense-only, sparse-only and reranked.
- ac-9: Only test files changed for this task.
