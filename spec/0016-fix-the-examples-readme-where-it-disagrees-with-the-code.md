---
$schema: wanda-ide/spec/1
id: '0016'
title: 'Fix the examples README where it disagrees with the code'
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-17
depends_on: []
tags: [onboarding, docs]
batch: core-docs
ac:
  - id: ac-1
    text: 'The `--follow` example in the examples README puts its Cypher string in double quotes, inside single shell quotes.'
    state: open
  - id: ac-2
    text: 'Every `fmql` command in the examples README, run from the repository root, exits with code 0.'
    state: open
  - id: ac-3
    text: 'The examples README no longer says that the sample vault has every wikilink shape fmql reads.'
    state: open
  - id: ac-4
    text: 'Only the examples README changes.'
    state: open
---

# Fix the examples README where it disagrees with the code

## Goal

One command in the examples README fails, and it claims the sample vault has every wikilink shape. Fix both.
