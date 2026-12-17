---
$schema: wanda-ide/spec/1
id: '0014'
title: 'Fix docs/fmql-semantic.md where it disagrees with the code'
status: todo
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, docs]
batch: semantic-docs
ac:
  - id: ac-1
    text: 'docs/fmql-semantic.md lists the dependencies that fmql-semantic''s package file declares, with `apsw` for all SQLite access and the optional `progress` extra for `tqdm`.'
    state: open
  - id: ac-2
    text: 'docs/fmql-semantic.md uses only options that `fmql index` and `fmql search` have: `-w`, `--field` or `--option fields=a,b`, and `--option` keys for the settings.'
    state: open
  - id: ac-3
    text: 'docs/fmql-semantic.md offers no way to force reranking on, since none exists.'
    state: open
  - id: ac-4
    text: 'docs/fmql-semantic.md says that a build writes the index in place, in WAL mode, and commits after each embedding batch.'
    state: open
  - id: ac-5
    text: 'docs/fmql-semantic.md says that an interrupted build keeps the batches it has committed.'
    state: open
  - id: ac-6
    text: 'docs/fmql-semantic.md says that the progress bar needs the `progress` extra and a terminal.'
    state: open
  - id: ac-7
    text: 'docs/fmql-semantic.md says that dense retrieval uses L2 distance and scores by its negation, not by cosine similarity.'
    state: open
  - id: ac-8
    text: 'docs/fmql-semantic.md says that sparse-only scores are the negated BM25 score.'
    state: open
  - id: ac-9
    text: 'docs/fmql-semantic.md names the rerank candidate count `reranker_top_n`, or `FMQL_RERANKER_TOP_N`, with its default of 50.'
    state: open
  - id: ac-10
    text: 'docs/fmql-semantic.md lists the tables `meta`, `packets`, `vectors` and `packets_fts`, and names no `packet_vectors` table.'
    state: open
  - id: ac-11
    text: 'docs/fmql-semantic.md says that a row of `packets` shares its id with its rows in `vectors` and `packets_fts`.'
    state: open
  - id: ac-12
    text: 'docs/fmql-semantic.md says that the tests replace LiteLLM''s embedding and rerank calls with fakes.'
    state: open
  - id: ac-13
    text: 'docs/fmql-semantic.md says that there are no live smoke tests, and that CI requires no coverage for this package.'
    state: open
  - id: ac-14
    text: 'docs/fmql-semantic.md says that the missing-model error names `FMQL_EMBEDDING_MODEL`, `--option env=`, `--option model=` and the LiteLLM docs.'
    state: open
  - id: ac-15
    text: 'docs/fmql-semantic.md says that for a query the error also suggests `--option sparse_only=true`.'
    state: open
  - id: ac-16
    text: 'Only docs/fmql-semantic.md changes.'
    state: open
---

# Fix docs/fmql-semantic.md where it disagrees with the code

## Goal

docs/fmql-semantic.md differs from the code in its dependencies, options, build, scores, option names, index tables, tests and error message. Fix it.
