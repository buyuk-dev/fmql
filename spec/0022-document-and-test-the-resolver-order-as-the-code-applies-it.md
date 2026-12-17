---
$schema: wanda-ide/spec/1
id: '0022'
title: 'Document and test the resolver order as the code applies it'
status: draft
priority: 2
created: 2026-12-17
updated: 2026-12-17
depends_on: ['0008']
tags: [onboarding, tests, docs]
ac:
  - id: ac-1
    text: 'A library test finds that a MATCH relation on a field returns the pairs from the resolver WORKSPACE.md sets for that field, not from the workspace''s default resolver.'
    state: open
  - id: ac-2
    text: 'A CLI test finds that `fmql query` with `--resolver` returns the pairs from the resolver WORKSPACE.md sets for the field, not from the one `--resolver` names.'
    state: open
  - id: ac-3
    text: 'A CLI test finds that `fmql update --dry-run` with `--resolver` shows a change to the document the WORKSPACE.md resolver picks, and writes nothing.'
    state: open
  - id: ac-4
    text: 'Each of these tests fails if `--resolver` or the default resolver wins over WORKSPACE.md.'
    state: open
  - id: ac-5
    text: 'The README gives the resolver order: a resolver given for the call, then the field''s binding in WORKSPACE.md, then the default resolver, then `path`.'
    state: open
  - id: ac-6
    text: 'The README says that `--resolver` sets the default resolver on `fmql query` and `fmql update`, so a field''s binding in WORKSPACE.md wins over it.'
    state: open
  - id: ac-7
    text: 'The README says that `--resolver` is the resolver for the call with `--follow` and on `fmql subgraph`, so it wins there.'
    state: open
  - id: ac-8
    text: 'Only test files and the README change.'
    state: open
---

# Document and test the resolver order as the code applies it

## Goal

In a MATCH relation, a field's resolver in WORKSPACE.md wins over `--resolver`. The README says `--resolver` always wins, and no test checks either. Make the README say what the code does, and pin it with tests.

## Notes

With `--follow` on `fmql query`, `--resolver` is also the resolver for the call, which wins; a test covers that case already.

## Decisions

- [ ] The code's order stands: `--resolver` sets a default, and a field's own binding in WORKSPACE.md is more specific, so it wins.
