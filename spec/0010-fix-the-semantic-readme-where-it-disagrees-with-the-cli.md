---
$schema: wanda-ide/spec/1
id: '0010'
title: 'Fix the semantic README where it disagrees with the CLI'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, docs]
batch: semantic-docs
ac:
  - id: ac-1
    text: 'The semantic README builds the index with `fmql index -w ./my-notes --backend semantic`.'
    state: done
  - id: ac-2
    text: 'The semantic README says that a dotenv file passed with `--option env=` puts every key it holds into the environment, `FMQL_*` keys included.'
    state: done
  - id: ac-3
    text: 'The semantic README says that a key already set in the environment keeps its value.'
    state: done
  - id: ac-4
    text: 'Only the semantic README changes.'
    state: done
runs:
  - 20261217T234838Z-batch-semantic-docs-0010
---

# Fix the semantic README where it disagrees with the CLI

## Goal

The semantic README, which is also its PyPI page, passes the workspace to `fmql index` the wrong way and says a dotenv file sets fewer keys than it does. Fix both.

## Report

- ac-1: packages/fmql-semantic/README.md "Use" block now builds with `fmql index -w ./my-notes --backend semantic` (was a positional `./my-notes`; `fmql index` in packages/fmql/src/fmql/cli/cmd_index.py takes no positional, only `-w/--workspace`). Checked with `grep -n "fmql index" packages/fmql-semantic/README.md`.
- ac-2: README "Environment variables" paragraph now says a dotenv file passed via `--option env=` puts every key it holds into `os.environ`, `FMQL_*` keys included (was: only non-`FMQL_*` keys). Matches config.py `resolve_config`, which calls `os.environ.setdefault(key, value)` for every parsed key.
- ac-3: same paragraph says a key already set in the environment keeps its value there (the `setdefault` above), and that the `FMQL_*` settings fmql-semantic reads still take the dotenv value per the README's precedence list (config.py layers dotenv over the environment).
- ac-4: task 0010's change is packages/fmql-semantic/README.md only (`git status --short`: the only other non-spec file changed, docs/fmql-semantic.md, is task 0014's). `make format` left all code unchanged.
