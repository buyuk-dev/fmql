---
$schema: wanda-ide/spec/1
id: '0035'
title: 'Test the semantic query options and the scores of each mode'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests, semantic]
batch: semantic
ac:
  - id: ac-1
    text: 'A `fetch_k` smaller than `k` caps the hits of a sparse-only or dense-only query.'
    state: open
  - id: ac-2
    text: '`reranker_top_n` caps how many documents go to the reranker.'
    state: open
  - id: ac-3
    text: 'A reranked query returns at most `reranker_top_n` hits, even when `k` is larger.'
    state: open
  - id: ac-4
    text: 'Hybrid scores equal reciprocal rank fusion with k of 60, worked out in the test from the dense and sparse ranks.'
    state: open
  - id: ac-5
    text: 'Reranked scores are the reranker''s own scores.'
    state: open
  - id: ac-6
    text: 'Dense-only scores are the negated distance: 0 or below, highest first.'
    state: open
  - id: ac-7
    text: 'Sparse-only scores are the negated BM25 score: above 0, highest first.'
    state: open
  - id: ac-8
    text: 'No hit has a snippet, in any mode.'
    state: open
  - id: ac-9
    text: 'Only test files change.'
    state: open
---

# Test the semantic query options and the scores of each mode

## Goal

The query options `fetch_k` and `reranker_top_n`, and the score values of each mode, have no test. Pin them as they behave today.
