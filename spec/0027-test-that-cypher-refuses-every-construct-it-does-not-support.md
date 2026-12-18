---
$schema: wanda-ide/spec/1
id: '0027'
title: 'Test that Cypher refuses every construct it does not support'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests]
batch: cypher
ac:
  - id: ac-1
    text: 'For each of `allShortestPaths`, `UNION`, `CALL`, `min(`, `max(` and `collect(`, a test finds that a query using it is refused with a message naming it.'
    state: done
  - id: ac-2
    text: 'Only test files change.'
    state: done
runs:
  - 20261218T001356Z-batch-cypher-0004
---

# Test that Cypher refuses every construct it does not support

## Goal

Most unsupported Cypher constructs have a test that they are refused, but six do not. Add them.

## Report

- ac-1: Added `test_unsupported_construct_refused_by_name` to `packages/fmql/tests/test_cypher.py`, parametrized over a query using each of `allShortestPaths`, `UNION`, `CALL`, `min(`, `max(` and `collect(`; each asserts `CypherUnsupported` with a message containing that name (`pytest.raises(..., match=re.escape(name))`). All six pass, on the code before this batch too (run against the HEAD source on `PYTHONPATH`), so they pin existing behaviour.
- ac-2: This task's change is the new test in `packages/fmql/tests/test_cypher.py` (and its `import re`) only; no source file changes for it.
