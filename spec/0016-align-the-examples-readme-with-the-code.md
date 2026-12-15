---
id: '0016'
title: Align the examples README with the code
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, docs]
ac:
  - id: ac-1
    text: 'The `--follow` example (line 38) writes its string literal in double quotes, inside a single-quoted shell argument (`''MATCH (n) WHERE n._id = "Index.md" RETURN n''`); with the single-quoted literal it has now, it exits 2 with a `cypher parse error`.'
    state: open
  - id: ac-2
    text: 'Line 8 does not say that the vault exercises every wikilink shape fmql understands: it has no embed (`![[X]]`), no `#heading` link and no `^block` link, all of which fmql parses.'
    state: open
  - id: ac-3
    text: 'Every `fmql` command in `examples/README.md`, run from the repository root, exits 0.'
    state: open
  - id: ac-4
    text: 'Only `examples/README.md` changes.'
    state: open
---

# Align the examples README with the code

## Goal

Make `examples/README.md` run as written and describe what the sample vault covers, with no change to the code or the vault.

## Notes

Found by the documents stage of onboarding on 2026-12-15 (`.wanda/architecture/documents.md`, "`examples/README.md`").

- **Quotes (ac-1).** The Cypher grammar's strings are Lark's `ESCAPED_STRING`, double quotes only (`packages/fmql/src/fmql/cypher/grammar.lark`). Run from the repository root: `.venv/bin/fmql query "MATCH (n) WHERE n._id = 'Index.md' RETURN n" --follow mentions --depth 1 -w examples/vault_1` printed `error: cypher parse error: No terminal matches ''' …` and exited 2; with `'… n._id = "Index.md" …'` it printed the five reachable notes.
- **Shapes (ac-2).** `packages/fmql/src/fmql/wikilinks.py` parses `![[X]]` as `embeds` (ADR 0013) and strips `#heading` and `^block-id` fragments (line 54). `grep -rn '!\[\[\|#\|\^' examples/vault_1` finds none of them in links. Adding notes to the vault is out of scope here; the README only needs to stop claiming them.
- **Runs (ac-3).** The other five commands in the README and the `subgraph` export were run from the repository root on 2026-12-15 and gave the edges the README describes (`mentions` from `Index.md`, `owner`, `contributors`, the mixed-list `relates_to`, and the `[[Ghost]]` warning under `--diagnose`).
