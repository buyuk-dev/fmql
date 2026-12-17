---
$schema: wanda-ide/spec/1
id: '0010'
title: 'Fix the semantic README where it disagrees with the CLI'
status: todo
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, docs]
batch: semantic-docs
ac:
  - id: ac-1
    text: 'The semantic README builds the index with `fmql index -w ./my-notes --backend semantic`.'
    state: open
  - id: ac-2
    text: 'The semantic README says that a dotenv file passed with `--option env=` puts every key it holds into the environment, `FMQL_*` keys included.'
    state: open
  - id: ac-3
    text: 'The semantic README says that a key already set in the environment keeps its value.'
    state: open
  - id: ac-4
    text: 'Only the semantic README changes.'
    state: open
---

# Fix the semantic README where it disagrees with the CLI

## Goal

The semantic README, which is also its PyPI page, passes the workspace to `fmql index` the wrong way and says a dotenv file sets fewer keys than it does. Fix both.
