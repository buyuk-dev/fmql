---
$schema: wanda-ide/spec/1
id: '0015'
title: 'Say in docs/monorepo.md that fmql-semantic is released'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, docs]
batch: core-docs
ac:
  - id: ac-1
    text: 'docs/monorepo.md says that fmql-semantic has been released.'
    state: done
  - id: ac-2
    text: 'docs/monorepo.md marks its Migration section as done.'
    state: done
  - id: ac-3
    text: 'Only docs/monorepo.md changes.'
    state: done
runs:
  - 20261217T235655Z-batch-core-docs-0008
---

# Say in docs/monorepo.md that fmql-semantic is released

## Goal

docs/monorepo.md says fmql-semantic comes in a later release, and its migration reads as still to do. Both are done.

## Report

- ac-1: docs/monorepo.md now says, in its **What:** line, that `fmql-semantic` has been released, its first release tagged `semantic-v0.1.0`, and the layout comment says it is released on its own `semantic-v*` tags; checked against `git tag -l 'semantic-v*'` (semantic-v0.1.0 to v0.1.2) and packages/fmql-semantic/CHANGELOG.md (0.1.0 of 2026-04-17).
- ac-2: The heading is now `## Migration (done)`, its intro says every step is done and the list is the record of it, and the steps and closing paragraph are in the past tense; step 5 names the CI workflows that publish on the new tags, checked in .github/workflows/publish-core.yml (`core-v*`) and publish-semantic.yml (`semantic-v*`).
- ac-3: This task's edit touches docs/monorepo.md alone (`git diff --stat -- docs/monorepo.md`: 10 insertions, 10 deletions); checked with `git status --short` that every other changed file belongs to another task of the batch or is a task file.
