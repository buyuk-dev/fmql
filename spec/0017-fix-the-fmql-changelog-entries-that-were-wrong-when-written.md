---
$schema: wanda-ide/spec/1
id: '0017'
title: 'Fix the fmql changelog entries that were wrong when written'
status: draft
priority: 2
created: 2026-12-15
updated: 2026-12-17
depends_on: []
tags: [onboarding, docs]
batch: core-docs
ac:
  - id: ac-1
    text: 'The 0.3.0 entries of the fmql changelog no longer say that `fmql update` gained a `:=` operator.'
    state: open
  - id: ac-2
    text: 'No other changelog entry changes.'
    state: open
  - id: ac-3
    text: 'The 0.3.0 changelog entry on RETURN literals gives an example without `AS`, such as `RETURN t, "active"`.'
    state: open
  - id: ac-4
    text: 'The 0.3.0 changelog entry on pseudo-fields says that `_id` is another name for `_path`, the document''s path from the workspace root.'
    state: open
  - id: ac-5
    text: 'The 0.2.0 changelog links to the plugin design that exists, `docs/plugins.md`.'
    state: open
---

# Fix the fmql changelog entries that were wrong when written

## Goal

Four entries of the fmql changelog were wrong on the day they were written: the `:=` operator, a RETURN example, `_id`, and a link. Fix them, and leave every other entry as it is.

## Notes

A changelog records what each release did. Entries that were true when written stay as they are, even where later work changed them.
