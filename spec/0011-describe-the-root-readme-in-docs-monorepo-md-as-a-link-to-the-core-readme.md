---
$schema: wanda-ide/spec/1
id: '0011'
title: 'Describe the root README in docs/monorepo.md as a link to the core README'
status: done
priority: 2
created: 2026-12-17
updated: 2026-12-18
depends_on: ['0015']
tags: [onboarding, docs]
ac:
  - id: ac-1
    text: 'docs/monorepo.md says that the root README is a link to the core package''s README, which is also its PyPI page.'
    state: done
  - id: ac-2
    text: 'Only docs/monorepo.md changes.'
    state: done
runs:
  - 20261217T235655Z-0011-describe-the-root-readme-in-docs-monorepo-md-as-a-link-to-the-core-readme
---

# Describe the root README in docs/monorepo.md as a link to the core README

## Goal

docs/monorepo.md says the root README is a short overview of the monorepo. It is a link to the core README. Describe it as it is.

## Decisions

- [x] The root README stays a link to the core README, so the repository and PyPI show one page; docs/monorepo.md follows it.

## Report

- ac-1: docs/monorepo.md now says that the top-level README.md is a link to the core package's README (a symbolic link to packages/fmql/README.md), and that this file is the GitHub homepage and fmql's PyPI page. Checked: `readlink README.md` prints packages/fmql/README.md, and packages/fmql/pyproject.toml sets `readme = "README.md"`.
- ac-2: `git diff --stat` shows docs/monorepo.md as the only changed file besides this task file (its states and this Report). `make format` left every file unchanged.
