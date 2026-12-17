---
$schema: wanda-ide/spec/1
id: '0004'
title: 'Test Cypher''s >= and <= comparisons and its *n and *..b path lengths'
status: todo
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, tests]
batch: cypher
ac:
  - id: ac-1
    text: 'A value equal to the bound matches both `>=` and `<=`, for whole numbers, decimals, text and dates.'
    state: open
  - id: ac-2
    text: 'A value of another YAML type, such as a true-or-false value against a number, or a missing field, matches neither.'
    state: open
  - id: ac-3
    text: 'Each comparison returns the same documents as the `gte` or `lte` keyword filter on the same workspace.'
    state: open
  - id: ac-4
    text: 'On a chain of documents, a test pins the rows that `*n` and `*..b` return.'
    state: open
  - id: ac-5
    text: 'A test finds that `*n` and `*..b` mean the same as `*1..n` and `*1..b`.'
    state: open
  - id: ac-6
    text: 'A comment in the test says that fmql reads `*n` as one to n hops, while Neo4j reads it as exactly n.'
    state: open
  - id: ac-7
    text: 'A test finds that `*0` and `*3..1` are errors, and pins what `*..0` does today.'
    state: open
  - id: ac-8
    text: 'Only test files change.'
    state: open
---

# Test Cypher's >= and <= comparisons and its *n and *..b path lengths

## Goal

`>=` and `<=` in a WHERE, and the path lengths `*n` and `*..b`, have no test. Pin them as they behave today.
