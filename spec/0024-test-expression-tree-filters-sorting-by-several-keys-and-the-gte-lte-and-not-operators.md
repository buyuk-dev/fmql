---
$schema: wanda-ide/spec/1
id: '0024'
title: 'Test expression-tree filters, sorting by several keys, and the gte, lte and not operators'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: []
tags: [onboarding, tests]
batch: query
ac:
  - id: ac-1
    text: 'A test filters a query with an expression tree that joins field conditions with and, or and not, and gets the documents it expects.'
    state: open
  - id: ac-2
    text: 'A test sorts a query by two keys, one of them descending and with a set place for missing values, and gets the documents in the order it expects.'
    state: open
  - id: ac-3
    text: 'A value equal to the bound matches both `gte` and `lte`.'
    state: open
  - id: ac-4
    text: 'A value of another YAML type, or a missing field, matches neither `gte` nor `lte`.'
    state: open
  - id: ac-5
    text: '`not` matches the same documents as `ne`, documents without the field included.'
    state: open
  - id: ac-6
    text: 'Only test files change.'
    state: open
---

# Test expression-tree filters, sorting by several keys, and the gte, lte and not operators

## Goal

Three ways to filter and sort a query have no test: an expression tree, several sort keys, and the operators `gte`, `lte` and `not`. Pin them as they behave today.
