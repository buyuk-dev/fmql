---
$schema: wanda-ide/spec/1
id: '0034'
title: 'Test what the semantic backend sends to LiteLLM and to the reranker'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests, semantic]
batch: semantic
ac:
  - id: ac-1
    text: 'A build makes one probe call, then calls in batches of the set size, each with the model and the text.'
    state: done
  - id: ac-2
    text: 'Each call carries the API base and key given with `--option`, or else with `FMQL_EMBEDDING_API_BASE` and `FMQL_EMBEDDING_API_KEY`.'
    state: done
  - id: ac-3
    text: 'A query sends the same API base and key with its text.'
    state: done
  - id: ac-4
    text: 'The tests use made-up keys and URLs only.'
    state: done
  - id: ac-5
    text: 'The reranker gets the model, the query, `top_n`, and the text of the best `reranker_top_n` candidates in their fused order.'
    state: done
  - id: ac-6
    text: 'The reranker gets the API base and key when they are set, and neither when they are not.'
    state: done
  - id: ac-7
    text: 'A rerank result that has `score` but no `relevance_score` is ordered and scored by `score`.'
    state: done
  - id: ac-8
    text: 'A rerank result with neither scores 0.'
    state: done
  - id: ac-9
    text: 'Only test files change.'
    state: done
runs:
  - 20261218T002737Z-batch-semantic-0006
---

# Test what the semantic backend sends to LiteLLM and to the reranker

## Goal

No test checks what the semantic backend passes to LiteLLM's embedding call or to the reranker, or how it reads a rerank result without `relevance_score`. Pin them.

## Report

All in `packages/fmql-semantic/tests/test_litellm_calls.py` (with a `Recording` wrapper added to `tests/fakes/provider.py`); run with pytest, all pass.

- ac-1: `test_build_probes_once_then_embeds_in_batches`: probe call, then batches of 2, 2, 1, each with the model and the document text.
- ac-2: Same test, parametrized: the API base and key come from `--option`-style options, or from `FMQL_EMBEDDING_API_BASE`/`_KEY`; `test_build_sends_no_api_base_or_key_when_unset` covers neither.
- ac-3: `test_query_embeds_its_text_with_api_base_and_key`, options and env.
- ac-4: Only `http://embeddings.invalid/v1` and `sk-made-up-key`.
- ac-5: `test_reranker_gets_the_best_candidates_in_fused_order`: model, query, `top_n`, and the first 3 documents in the fused order (taken from a `no_rerank` query).
- ac-6: `test_reranker_gets_api_base_and_key_when_set` and `..._neither_when_they_are_not_set`.
- ac-7: `test_rerank_result_with_score_but_no_relevance_score_is_ordered_by_score`.
- ac-8: `test_rerank_result_with_neither_score_scores_zero`.
- ac-9: Only test files changed for this task.
