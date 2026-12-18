---
$schema: wanda-ide/spec/2
id: 45
title: 'Correct the -w and --index defaults in the semantic search docs'
status: done
priority: 2
tags:
  - tech-debt
from:
  - 0010-fix-the-semantic-readme-where-it-disagrees-with-the-cli
  - 0014-fix-docs-fmql-semantic-md-where-it-disagrees-with-the-code
created: 2026-12-18
updated: 2026-12-18
depends_on: []
ac:
  - id: ac-1
    text: "Search -w default misstated (docs/fmql-semantic.md:61). What is wrong: The rewritten `fmql search` block says `-w, --workspace PATH Default: current directory.` and `--index LOCATION Default: <workspace>/.fmql/semantic.db`. For the semantic backend, `search_cmd` (packages/fmql/src/fmql/cli/cmd_index.py:229-238) works out an index location only when `-w` is passed. With neither `-w` nor `--index`, `fmql search q --backend semantic` exits 2 with \"backend 'semantic' is indexed; pass --index LOCATION or --workspace\" (checked by running it in an empty folder). Why it matters: The task is to make the doc agree with the code, and this line, added by the change, creates a new disagreement. A reader who leaves out `-w` because the doc says it defaults to the current folder gets an error. What to do: The doc's `fmql search` block says that `-w/--workspace` has no default for the semantic backend and that `-w` or `--index` must be given. It says `--index` defaults to `<workspace>/.fmql/semantic.db` only when `-w` is passed."
    state: done
description: The fmql search block says -w defaults to the current directory, but semantic search exits 2 when given neither -w nor --index. A reader who leaves out -w gets an error.
runs:
  - 20261218T000102Z-0045-correct-the-w-and-index-defaults-in-the-semantic
---

# Correct the -w and --index defaults in the semantic search docs

## Goal

Pay off the tech debt the review of batch-semantic-docs-0010 (0010-fix-the-semantic-readme-where-it-disagrees-with-the-cli, 0014-fix-docs-fmql-semantic-md-where-it-disagrees-with-the-code) left when it landed: the findings that were not fixed in its run (ADR 0061). Each is a criterion here.

## Notes

- ac-1: review-1 of `reviews/batch-semantic-docs-0010.md`; the reviewer answered yes to: introduced, own-code.
- Filed by the harness, when the task landed.

## Report

- ac-1: Edited the `fmql search` block in docs/fmql-semantic.md. It now says `-w/--workspace` has no default for the semantic backend (pass `-w` or `--index`). It says `--index` defaults to `<workspace>/.fmql/semantic.db` only when `-w` is passed. Checked against `search_cmd` in packages/fmql/src/fmql/cli/cmd_index.py:229-238. `make format` ran clean.
