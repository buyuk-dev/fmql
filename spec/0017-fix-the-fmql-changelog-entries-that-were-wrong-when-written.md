---
$schema: wanda-ide/spec/1
id: '0017'
title: 'Fix the fmql changelog entries that were wrong when written'
status: done
priority: 2
created: 2026-12-15
updated: 2026-12-18
depends_on: []
tags: [onboarding, docs]
batch: core-docs
ac:
  - id: ac-1
    text: 'The 0.3.0 entries of the fmql changelog no longer say that `fmql update` gained a `:=` operator.'
    state: done
  - id: ac-2
    text: 'No other changelog entry changes.'
    state: done
  - id: ac-3
    text: 'The 0.3.0 changelog entry on RETURN literals gives an example without `AS`, such as `RETURN t, "active"`.'
    state: done
  - id: ac-4
    text: 'The 0.3.0 changelog entry on pseudo-fields says that `_id` is another name for `_path`, the document''s path from the workspace root.'
    state: done
  - id: ac-5
    text: 'The 0.2.0 changelog links to the plugin design that exists, `docs/plugins.md`.'
    state: done
runs:
  - 20261217T235655Z-batch-core-docs-0008
---

# Fix the fmql changelog entries that were wrong when written

## Goal

Four entries of the fmql changelog were wrong on the day they were written: the `:=` operator, a RETURN example, `_id`, and a link. Fix them, and leave every other entry as it is.

## Notes

A changelog records what each release did. Entries that were true when written stay as they are, even where later work changed them.

## Report

- ac-1: The 0.3.0 entry on a `:=` JSON operator, which never shipped (core-v0.3.0's grammar.lark has no `:=`; the only `:=` in its source is an error hint in cli/_coerce.py), now records what 0.3.0 had for list values: Cypher list literals in `SET` (`list_lit` in core-v0.3.0's grammar.lark), e.g. `SET t.tags = ["a", "b"]`; `fmql update 'MATCH (t) SET t.tags = ["a", "b"]' --yes` on a temp workspace exited 0 and wrote the list.
- ac-2: `git diff -- packages/fmql/CHANGELOG.md` shows 4 lines changed, the four entries this task names (`:=`, the RETURN literal example, `_id`, the 0.2.0 plugin link); no other line changed.
- ac-3: The RETURN literals entry now gives `RETURN t, "active"`; core-v0.3.0's grammar has no `AS` keyword, and `fmql query 'MATCH (t) RETURN t, "active" AS status'` fails to parse while `fmql query 'MATCH (t) RETURN t, "active"'` exits 0 and prints `a.md	active`.
- ac-4: The pseudo-fields entry now says that `_id` is another name for `_path`, the document's path from the workspace root (ADR 0003, and `PSEUDO_FIELDS` in core-v0.3.0's cypher/expr.py); `fmql query 'MATCH (t) RETURN t._id, t._path' --format json` gives `["a.md", "a.md"]`.
- ac-5: The 0.2.0 entry now links `[docs/plugins.md](../../docs/plugins.md)` instead of the missing docs/plugins_arch.md; the path, relative to packages/fmql/CHANGELOG.md like the file's other `../../docs/` link, resolves to the existing docs/plugins.md.
