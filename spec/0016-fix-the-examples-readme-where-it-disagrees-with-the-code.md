---
$schema: wanda-ide/spec/1
id: '0016'
title: 'Fix the examples README where it disagrees with the code'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, docs]
batch: core-docs
ac:
  - id: ac-1
    text: 'The `--follow` example in the examples README puts its Cypher string in double quotes, inside single shell quotes.'
    state: done
  - id: ac-2
    text: 'Every `fmql` command in the examples README, run from the repository root, exits with code 0.'
    state: done
  - id: ac-3
    text: 'The examples README no longer says that the sample vault has every wikilink shape fmql reads.'
    state: done
  - id: ac-4
    text: 'Only the examples README changes.'
    state: done
runs:
  - 20261217T235655Z-batch-core-docs-0008
---

# Fix the examples README where it disagrees with the code

## Goal

One command in the examples README fails, and it claims the sample vault has every wikilink shape. Fix both.

## Report

- ac-1: The `--follow` example is now `fmql query 'MATCH (n) WHERE n._id = "Index.md" RETURN n' --follow mentions --depth 1 -w examples/vault_1`; the old form, with the Cypher string in single quotes, failed with `cypher parse error: No terminal matches '''` and exit 2, and the new one exits 0 and lists the five notes Index links to.
- ac-2: A script pulled every `fmql` command from the README's bash blocks (7, continuation lines joined) and ran each with `uv run` from the repository root: all 7 exited 0 (the six queries, then the `subgraph` export that writes /tmp/vault_1.cyjs); `git status` showed examples/vault_1 unchanged.
- ac-3: The vault_1 intro now says it exercises a sample of the wikilink shapes fmql understands, the ones listed below, instead of every shape.
- ac-4: This task's edit touches examples/README.md alone (`git status --short examples/` shows only it); every other changed file in the branch belongs to another task of the batch or is a task file.
