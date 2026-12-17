---
$schema: wanda-ide/spec/1
id: '0011'
title: 'Describe the root README in docs/monorepo.md as a link to the core README'
status: todo
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: ['0015']
tags: [onboarding, docs]
ac:
  - id: ac-1
    text: 'docs/monorepo.md says that the root README is a link to the core package''s README, which is also its PyPI page.'
    state: open
  - id: ac-2
    text: 'Only docs/monorepo.md changes.'
    state: open
---

# Describe the root README in docs/monorepo.md as a link to the core README

## Goal

docs/monorepo.md says the root README is a short overview of the monorepo. It is a link to the core README. Describe it as it is.

## Decisions

- [x] The root README stays a link to the core README, so the repository and PyPI show one page; docs/monorepo.md follows it.
