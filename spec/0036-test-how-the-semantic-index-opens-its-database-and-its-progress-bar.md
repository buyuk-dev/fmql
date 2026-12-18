---
$schema: wanda-ide/spec/1
id: '0036'
title: 'Test how the semantic index opens its database, and its progress bar'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests, semantic]
batch: semantic
ac:
  - id: ac-1
    text: 'After a build, the index file is in WAL mode.'
    state: done
  - id: ac-2
    text: 'A connection that can write has `synchronous` set to NORMAL.'
    state: done
  - id: ac-3
    text: 'When sqlite-vec fails to load, a sparse-only query still returns hits and a hybrid query fails.'
    state: done
  - id: ac-4
    text: 'With no terminal, or nothing to embed, no progress bar shows.'
    state: done
  - id: ac-5
    text: 'With a terminal and tqdm installed, a bar shows, named for its task and counting documents.'
    state: done
  - id: ac-6
    text: 'With tqdm missing, no bar shows and nothing fails.'
    state: done
  - id: ac-7
    text: 'Only test files change.'
    state: done
runs:
  - 20261218T002737Z-batch-semantic-0006
---

# Test how the semantic index opens its database, and its progress bar

## Goal

No test checks how the semantic index sets up its database, that a sparse-only query needs no sqlite-vec, or when the progress bar shows. Pin them.

## Report

All in `packages/fmql-semantic/tests/test_index_setup.py`; run with pytest, all pass.

- ac-1: `test_built_index_is_in_wal_mode`.
- ac-2: `test_writable_connection_syncs_normal` (`PRAGMA synchronous` is 1).
- ac-3: `test_sparse_only_query_needs_no_sqlite_vec_but_hybrid_does`: the sqlite-vec load is made to fail; sparse-only returns hits, hybrid raises.
- ac-4: `test_no_bar_without_a_terminal` and `test_no_bar_when_nothing_is_to_be_embedded` (a fake tqdm records any bar).
- ac-5: `test_bar_with_a_terminal_is_named_for_its_task_and_counts_documents`: desc `embedding`, total and count 3, unit `pkt`.
- ac-6: `test_no_bar_and_no_failure_when_tqdm_is_missing`.
- ac-7: Only test files changed for this task.
