---
id: '0017'
title: Correct the fmql changelog entries
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-15
depends_on: []
tags: [onboarding, docs]
ac:
  - id: ac-1
    text: 'The `[0.3.0]` "Added" entry for a `:=` JSON operator on `fmql update` is removed or corrected, since no released grammar has had `:=`.'
    state: open
  - id: ac-2
    text: 'The `[0.3.0]` entry on `RETURN` literals gives an example without `AS` (for example `RETURN t, "active"`), since the grammar has never accepted `AS`.'
    state: open
  - id: ac-3
    text: 'The `[0.3.0]` pseudo-field entry says that `_id` is an alias of `_path`, the workspace-relative path (ADR 0003), not a "resolver-aware id".'
    state: open
  - id: ac-4
    text: 'The `[0.2.0]` link to `docs/plugins_arch.md` points to the plugin design that exists, `../../docs/plugins.md`.'
    state: open
  - id: ac-5
    text: 'No other entry changes, and only `packages/fmql/CHANGELOG.md` changes.'
    state: open
---

# Correct the fmql changelog entries

## Goal

Make the released entries of `packages/fmql/CHANGELOG.md` say only what those releases contained, with no change to the code.

## Notes

Found by the documents stage of onboarding on 2026-12-15 (`.wanda/architecture/documents.md`, "`packages/fmql/CHANGELOG.md`"). A changelog records what each release did, so entries that were true when written stay as they are (for example the 0.3.0 `--diagnose` flag on `subgraph`, which `core-v0.3.0` had and ADR 0018 later removed). The four entries below were wrong on the day they were written, checked against the `core-v0.3.0` tag:

- **`:=` (ac-1).** `git show core-v0.3.0:packages/fmql/src/fmql/cypher/grammar.lark` has `set_op: EQ | PLUS_EQ`, and so does the current grammar. `:=` was the `fmql set` / `fmql append` syntax of task 0002 (`docs/tasks/0002-fmql-set-list-and-dict-values.md`), and those commands were deleted in the same release (the entry's own "Removed" section says so). List values are written with list literals: `SET t.tags = ["a", "b"]`.
- **`AS` (ac-2).** No `AS` keyword in the grammar at `core-v0.3.0` or now (`return_item` in `grammar.lark`); `RETURN t, "active" AS status` is a parse error. The column name of a literal is its source text (ADR 0007).
- **`_id` (ac-3).** `docs/decisions/0003-pseudo-field-id-aliases-path.md`: "`_id` aliases `_path`. Both evaluate to the workspace-relative POSIX path". `PSEUDO_FIELDS = ("_id", "_path")` in `packages/fmql/src/fmql/cypher/expr.py` at the tag.
- **Link (ac-4).** The link is relative to `packages/fmql/`, so it points at `packages/fmql/docs/plugins_arch.md`. `git log --all -- '*plugins_arch.md'` finds nothing: the design has been `docs/plugins.md` since it was added (commit `b270ea5`).
- Out of scope, for a person to plan: `fmql` has 23 commits after `core-v0.3.0` (wikilinks, markdown and directory links, diagnostics, the fast YAML path, workspace-relative paths) and the CHANGELOG has no "Unreleased" section for them (`.wanda/architecture/infrastructure.md`, "Release state seen in this clone").
- `packages/fmql/src/fmql/cli/_coerce.py` still tells users to "use ':=' for JSON parsing"; that is code, pinned as a known bug by spec `0005-regression-tests-for-the-fmql-cli` (ac-7), and stays out of this spec.
