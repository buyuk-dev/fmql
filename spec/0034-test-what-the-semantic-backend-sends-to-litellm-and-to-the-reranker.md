---
$schema: wanda-ide/spec/1
id: '0034'
title: 'Test what the semantic backend sends to LiteLLM and to the reranker'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests, semantic]
batch: semantic
ac:
  - id: ac-1
    text: 'A build makes one probe call, then calls in batches of the set size, each with the model and the text.'
    state: open
  - id: ac-2
    text: 'Each call carries the API base and key given with `--option`, or else with `FMQL_EMBEDDING_API_BASE` and `FMQL_EMBEDDING_API_KEY`.'
    state: open
  - id: ac-3
    text: 'A query sends the same API base and key with its text.'
    state: open
  - id: ac-4
    text: 'The tests use made-up keys and URLs only.'
    state: open
  - id: ac-5
    text: 'The reranker gets the model, the query, `top_n`, and the text of the best `reranker_top_n` candidates in their fused order.'
    state: open
  - id: ac-6
    text: 'The reranker gets the API base and key when they are set, and neither when they are not.'
    state: open
  - id: ac-7
    text: 'A rerank result that has `score` but no `relevance_score` is ordered and scored by `score`.'
    state: open
  - id: ac-8
    text: 'A rerank result with neither scores 0.'
    state: open
  - id: ac-9
    text: 'Only test files change.'
    state: open
---

# Test what the semantic backend sends to LiteLLM and to the reranker

## Goal

No test checks what the semantic backend passes to LiteLLM's embedding call or to the reranker, or how it reads a rerank result without `relevance_score`. Pin them.
